// 1.1 What happens when you open a link
// Program "hello_server" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node hello_server.ts (Node.js 22.18 or newer).

// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
import { once } from "node:events";
import { createServer } from "node:http";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

const server = createServer((request, response) => {
  console.log("server saw:", request.method, request.url, "from", request.socket.remoteAddress);
  const body = `Hello from the server. You asked for ${request.url}\n`;
  response.writeHead(200, { "Content-Type": "text/plain; charset=utf-8", "Content-Length": Buffer.byteLength(body) });
  response.end(body);
});
server.listen(PORT, "127.0.0.1");
await once(server, "listening");
console.log("server is listening on 127.0.0.1 port", PORT);

const answer = await fetch(`http://127.0.0.1:${PORT}/menu?table=7`);
console.log("client got:", answer.status, answer.statusText);
console.log("content type:", answer.headers.get("content-type"));
console.log("body:", (await answer.text()).trim());

try {
  await fetch(`http://127.0.0.1:${PORT + 1}/`);
} catch (error) {
  const cause = (error as { cause?: { code?: string } }).cause;
  if (cause?.code !== "ECONNREFUSED") throw error;
  console.log("port", PORT + 1, "answered: connection refused, no program listens there");
}
server.close();
