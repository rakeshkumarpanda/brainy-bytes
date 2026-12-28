// 1.1 What happens when you open a link
// Program "workers" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node workers.ts (Node.js 22.18 or newer).

// Five requests at once against a server that handles one at a time, then against one that
// looks after the other requests while one waits. Each request waits 0.2 s, as if it were waiting for a database.
import { once } from "node:events";
import { createServer, type RequestListener } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);
const never = new Int32Array(new SharedArrayBuffer(4));

const blocking: RequestListener = (_request, response) => {
  Atomics.wait(never, 0, 0, 200);
  response.writeHead(200, { Connection: "close" }).end("ok");
};

const giving: RequestListener = async (_request, response) => {
  await sleep(200);
  response.writeHead(200, { Connection: "close" }).end("ok");
};

async function oneRequest(): Promise<void> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/`);
  await answer.text();
}

async function fiveAtOnce(): Promise<number> {
  const start = performance.now();
  await Promise.all(Array.from({ length: 5 }, oneRequest));
  return (performance.now() - start) / 1000;
}

for (const [name, handler] of [["one request at a time", blocking], ["an event loop", giving]] as const) {
  const server = createServer(handler).listen(PORT, "127.0.0.1");
  await once(server, "listening");
  const took = await fiveAtOnce();
  server.close();
  await once(server, "close");
  console.log(`${name.padEnd(24)} 5 requests took ${took.toFixed(1)} s`);
}
