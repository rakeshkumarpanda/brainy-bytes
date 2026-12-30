// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Program "etag" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node etag.ts (Node.js 22.18 or newer).

// Version tags over real HTTP: they save bytes when we read, and they save work when two people write.
import { createHash } from "node:crypto";
import { once } from "node:events";
import http from "node:http";

type Page = { title: string; text: string };

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const page: Page = { title: "Opening hours", text: "Open from 9 to 5. ".repeat(40) };

function tag(): string {                                            // a fingerprint of the content, in quotes
  return `"${createHash("sha256").update(JSON.stringify(page)).digest("hex").slice(0, 10)}"`;
}

const server = http.createServer(async (request, response) => {
  let text = "";
  for await (const piece of request) text += piece;
  if (request.method === "GET") {
    if (request.headers["if-none-match"] === tag()) {               // you have this version already
      response.writeHead(304, { etag: tag() }).end();
    } else {
      response.writeHead(200, { etag: tag() }).end(JSON.stringify(page));
    }
    return;
  }
  const want = request.headers["if-match"];
  if (want === undefined) {
    response.writeHead(428).end();                                  // say which version you have changed
    return;
  }
  const change: Partial<Page> = JSON.parse(text);
  if (want !== tag()) {
    response.writeHead(412, { etag: tag() }).end();
    return;
  }
  Object.assign(page, change);
  response.writeHead(200, { etag: tag() }).end();
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function call(who: string, method: string, change?: Partial<Page>, headers: Record<string, string> = {}): Promise<[string, string]> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/pages/hours`, {
    method,
    body: change && JSON.stringify(change),
    headers: { connection: "close", ...headers },
  });
  const raw = await answer.text();
  const note = Object.entries(headers).map((pair) => pair.join(" ")).join(" ");
  const etag = answer.headers.get("etag");
  console.log(`${who.padEnd(6)} ${method} ${note.padEnd(28)} -> ${answer.status} ${answer.statusText}, ${raw.length} bytes, ETag ${etag}`);
  return [etag ?? "", raw];
}

const [old] = await call("phone", "GET");
await call("phone", "GET", undefined, { "If-None-Match": old });
console.log();
const [tagA] = await call("Asha", "GET");
const [tagB] = await call("Ben", "GET");
await call("Asha", "PUT", { text: "Open from 8 to 5." }, { "If-Match": tagA });
await call("Ben", "PUT", { title: "Hours" }, { "If-Match": tagB });
const [fresh, raw] = await call("Ben", "GET");
console.log("Ben now sees:", JSON.parse(raw).text);
await call("Ben", "PUT", { title: "Hours" }, { "If-Match": fresh });
await call("Carl", "PUT", { text: "Closed." });
console.log("at the end:", page);
server.close();
