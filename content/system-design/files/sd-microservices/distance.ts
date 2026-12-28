// 6.8 Monolith to microservices and back
// Program "distance" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node distance.ts (Node.js 22.18 or newer).

// The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const prices: Record<string, number> = { book: 20, pen: 2 };

function price(item: string): number {
  return prices[item];
}

const server = http.createServer((request, response) => {
  const item = request.url?.slice(1) ?? "";
  response.end(JSON.stringify({ price: price(item) }));
});

async function ask(item: string): Promise<number> {
  const answer = await fetch(`http://127.0.0.1:${PORT}/${item}`, { signal: AbortSignal.timeout(2000) });
  const body = (await answer.json()) as { price: number };
  return body.price;
}

await once(server.listen(PORT, "127.0.0.1"), "listening");

const N = 2000;
let start = performance.now();
let total = 0;
for (let i = 0; i < N; i++) total += price("book");
const near = performance.now() - start;

await ask("book");                                     // open the connection before the clock starts
start = performance.now();
let totalFar = 0;
for (let i = 0; i < N; i++) totalFar += await ask("book");
const far = performance.now() - start;

console.log("same answer:", total === totalFar);
console.log(`function call: ${(near / N * 1e3).toFixed(2).padStart(8)} microseconds`);
console.log(`HTTP call:     ${(far / N * 1e3).toFixed(0).padStart(8)} microseconds, over a network add the travel time`);
console.log(`factor: more than ${(10 ** Math.floor(Math.log10(far / near))).toLocaleString("en-US")}`);

server.close();
server.closeAllConnections();
await sleep(20);                                       // the price service is gone, and fetch has noticed it
console.log("function:", price("pen"));
try {
  console.log("service:", await ask("pen"));
} catch (error) {
  const reason = (error as Error).cause as NodeJS.ErrnoException;
  console.log("service:", reason.code);
}
