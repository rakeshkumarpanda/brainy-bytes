//@note The server is node:http, and the client is fetch, which keeps its connection open by itself.
// The same question three times: to a function, to a program on the same computer, and to one that is sometimes away.
import { once } from "node:events";
import http from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? "8601");
const prices: Record<string, number> = { book: 20, pen: 2 };

//@ The whole business rule. It is the same in both cases.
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
//@ Two thousand function calls.
for (let i = 0; i < N; i++) total += price("book");
const near = performance.now() - start;

//@ We are fair: the connection is already open.
await ask("book");                                     // open the connection before the clock starts
start = performance.now();
let totalFar = 0;
//@ Two thousand questions over HTTP.
for (let i = 0; i < N; i++) totalFar += await ask("book");
const far = performance.now() - start;

console.log("same answer:", total === totalFar);
console.log(`function call: ${(near / N * 1e3).toFixed(2).padStart(8)} microseconds`);
console.log(`HTTP call:     ${(far / N * 1e3).toFixed(0).padStart(8)} microseconds, over a network add the travel time`);
console.log(`factor: more than ${(10 ** Math.floor(Math.log10(far / near))).toLocaleString("en-US")}`);

//@ The price service has an accident.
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
