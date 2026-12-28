//@note In a browser the client is one line, new EventSource(address), and it sends Last-Event-ID by itself. Here node:http opens the line and readline cuts it into lines, so that you see what EventSource does.
// Server-sent events over one open HTTP answer. The line breaks once, and the client goes on where it stopped.
import { once } from "node:events";
import http from "node:http";
import { createInterface } from "node:readline";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const log = ["paid", "packed", "on the way", "at the door", "delivered"].map((state) => `order 12 is ${state}`);

const server = http.createServer(async (request, response) => {
  //@ The place from which this listener wants to go on.
  const start = Number(request.headers["last-event-id"] ?? 0);         // 0 for somebody new
  //@ Without a Content-Length, the answer simply goes on.
  response.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store" });
  response.write("retry: 2000\n\n");                                   // try again after 2 seconds
  for (let number = start + 1; number <= log.length; number++) {
    await sleep(50);                                                   // in real life: wait until something happens
    if (response.destroyed) return;                                    // the listener has gone
    response.write(`id: ${number}\ndata: ${log[number - 1]}\n\n`);
  }
  //@ A comment line. It is a sign of life and not an event.
  response.end(": nothing new, but the line is alive\n\n");
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

async function listen(last?: string, stopAfter = Infinity): Promise<string | undefined> {
  const headers: http.OutgoingHttpHeaders = { accept: "text/event-stream" };
  if (last) headers["last-event-id"] = last;
  const [answer] = (await once(http.get({ host: "127.0.0.1", port: PORT, path: "/orders/12/events", headers }), "response")) as [http.IncomingMessage];
  let event: Record<string, string> = {};
  let got = 0;
  for await (const line of createInterface({ input: answer })) {
    if (line.startsWith(":")) {
      console.log("   a comment:", line.slice(1).trim());
    } else if (line) {
      const [field, value] = line.split(": ");
      event[field] = value;
    //@ Here the lines collected so far become one event.
    } else if (event.data) {                                           // an empty line ends the event
      last = event.id;
      console.log(`   event ${last}: ${event.data}`);
      event = {};
      if (++got === stopAfter) {
        console.log("   the tunnel begins, the line is dead");
        break;
      }
    }
  }
  answer.destroy();
  return last;
}

console.log("first connection");
let last = await listen(undefined, 2);
console.log(`second connection, with Last-Event-ID: ${last}`);
last = await listen(last);
console.log("last event seen:", last);
server.close();
