// 3.4 Encoding and schema evolution
// Program "registry" in JavaScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node registry.js (Node.js 22 or newer).

// A small schema registry over HTTP: it gives every schema a number and refuses changes that break readers.
import { once } from "node:events";
import { createServer } from "node:http";
import { json } from "node:stream/consumers";
import { isDeepStrictEqual } from "node:util";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const schemas = [];                                             // all schemas
const history = [];                                             // and the numbers in order

function breaks(old, fresh) {                                   // can a new reader read old data?
  const known = new Set(old.fields.map((field) => field.name));
  return fresh.fields.filter((field) => !known.has(field.name) && !("default" in field)).map((field) => field.name);
}

function answer(response, status, body) {
  response.writeHead(status, { "Content-Type": "application/json" }).end(JSON.stringify(body));
}

const server = createServer(async (request, response) => {
  if (request.method === "GET") return answer(response, 200, schemas[Number(request.url?.split("/").at(-1))]);
  const fresh = await json(request);
  const known = schemas.findIndex((schema) => isDeepStrictEqual(schema, fresh));
  if (known >= 0) return answer(response, 200, { id: known });  // known already: the same number again
  const last = history.at(-1);
  const bad = last === undefined ? [] : breaks(schemas[last], fresh);
  if (bad.length > 0) {
    return answer(response, 409, { error: `not backward compatible: ${bad.join(", ")} has no default` });
  }
  schemas.push(fresh);
  history.push(schemas.length - 1);
  answer(response, 200, { id: schemas.length - 1 });
});

async function call(path, body) {
  const options = body && { method: "POST", body: JSON.stringify(body) };
  const response = await fetch(`http://127.0.0.1:${PORT}${path}`, options);
  return [response.status, await response.json()];
}

server.listen(PORT, "127.0.0.1");
await once(server, "listening");

const v1 = { name: "Order", fields: [{ name: "id", type: "int" }, { name: "item", type: "string" }] };
const v2 = { name: "Order", fields: [...v1.fields, { name: "city", type: "string" }] };
const v3 = { name: "Order", fields: [...v1.fields, { name: "city", type: "string", default: "unknown" }] };
for (const [name, schema] of [["version 1", v1], ["city, no default", v2], ["city, default", v3]]) {
  console.log(name.padEnd(17), ...await call("/schemas", schema));
}

// A message carries one marker byte, the number of its schema in 4 bytes, and then the data.
const [, { id }] = await call("/schemas", v3);
const head = Buffer.alloc(5);                                   // filled with zeros, so the marker is there
head.writeUInt32BE(id, 1);
const message = Buffer.concat([head, Buffer.from("\x36\x08rice\x08Pune")]);
console.log("message:", message.toString("hex").replace(/..(?=.)/g, "$& "));
const found = message.readUInt32BE(1);
const [, schema] = await call(`/schemas/${found}`);
console.log("the reader asks for schema", found, "->", schema.fields.map((field) => field.name));
server.close();
