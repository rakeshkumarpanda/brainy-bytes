//@note Node has a web server in the module node:http, and fetch is the client that is built into Node. No thread is started here. The event loop of Node looks after the server and the client in turn, whenever one of them has something to do.
// A real web server in about 40 lines: it listens on a port, reads requests and answers them.
import { once } from "node:events";
import { createServer } from "node:http";

//@ The port comes from the environment, so you can choose a free one.
const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

//@ This function runs for every request.
const server = createServer((request, response) => {
  //@ The server prints each request it sees, so you can watch the order of events.
  console.log("server saw:", request.method, request.url, "from", request.socket.remoteAddress);
  //@ The body is only text. The server decides what to send back.
  const body = `Hello from the server. You asked for ${request.url}\n`;
  //@ The status 200 means OK. The headers describe the body.
  response.writeHead(200, { "Content-Type": "text/plain; charset=utf-8", "Content-Length": Buffer.byteLength(body) });
  response.end(body);
});
//@ Listen on 127.0.0.1, your own machine, and wait until the port is ours.
server.listen(PORT, "127.0.0.1");
await once(server, "listening");
console.log("server is listening on 127.0.0.1 port", PORT);

//@ The client side: open a TCP connection to the same address and port, and ask for a path.
const answer = await fetch(`http://127.0.0.1:${PORT}/menu?table=7`);
console.log("client got:", answer.status, answer.statusText);
console.log("content type:", answer.headers.get("content-type"));
console.log("body:", (await answer.text()).trim());

try {
  //@ A port with no program behind it refuses the connection straight away.
  await fetch(`http://127.0.0.1:${PORT + 1}/`);
} catch (error) {
  const cause = (error as { cause?: { code?: string } }).cause;
  if (cause?.code !== "ECONNREFUSED") throw error;
  console.log("port", PORT + 1, "answered: connection refused, no program listens there");
}
server.close();
