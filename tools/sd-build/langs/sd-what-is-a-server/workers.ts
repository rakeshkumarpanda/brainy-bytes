//@note Node runs all requests of a program on one thread, so there is no server with a thread per request. The first server blocks this thread while it waits, so everybody stands in line. The second one waits with await, which gives the thread back, and the event loop looks after the other requests in the meantime. This is the third way in the text below.
//@varies The second line speaks of an event loop in place of a thread per request. The times are the same.
// Five requests at once against a server that handles one at a time, then against one that
// looks after the other requests while one waits. Each request waits 0.2 s, as if it were waiting for a database.
import { once } from "node:events";
import { createServer, type RequestListener } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const never = new Int32Array(new SharedArrayBuffer(4));

const blocking: RequestListener = (_request, response) => {
  //@ The database is thinking, and this call stops the only thread for 0.2 s.
  Atomics.wait(never, 0, 0, 200);
  response.writeHead(200, { Connection: "close" }).end("ok");
};

const giving: RequestListener = async (_request, response) => {
  //@ The same wait, but await lets the thread do other work until the time is over.
  await sleep(200);
  response.writeHead(200, { Connection: "close" }).end("ok");
};

async function oneRequest(): Promise<void> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/`);
  await answer.text();
}

async function fiveAtOnce(): Promise<number> {
  const start = performance.now();
  //@ Five clients at the same moment. None of them waits for the one before.
  await Promise.all(Array.from({ length: 5 }, oneRequest));
  return (performance.now() - start) / 1000;
}

//@ The same port and the same pause, only the way of waiting changes.
for (const [name, handler] of [["one request at a time", blocking], ["an event loop", giving]] as const) {
  const server = createServer(handler).listen(PORT, "127.0.0.1");
  await once(server, "listening");
  const took = await fiveAtOnce();
  server.close();
  await once(server, "close");
  console.log(`${name.padEnd(24)} 5 requests took ${took.toFixed(1)} s`);
}
