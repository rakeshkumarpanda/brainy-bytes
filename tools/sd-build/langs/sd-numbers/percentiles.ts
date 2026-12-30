//@note Node sends the headers and a short body in one piece by itself, so this version needs no line like wbufsize = -1. The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies Every request is timed on your computer, so the times differ a little. The p90 is about 2 ms here, because a timer of Node ends up to a millisecond late. The 15 slow requests are other ones than in Python.
// 1,000 real requests to a local server. Most answer at once, a few hit a slow path, as real services do.
import { once } from "node:events";
import { createServer } from "node:http";
import { setTimeout as sleep } from "node:timers/promises";

const PORT = Number(process.env.SD_HTTP_PORT ?? 8601);

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

//@ A fixed seed picks the same 15 slow requests on every run. This is 1.5 percent of all requests.
const random = mulberry32(7);
const slowPaths = new Set<number>();
while (slowPaths.size < 15) slowPaths.add(Math.floor(random() * 1000));

const server = createServer(async (request, response) => {
  const n = Number(request.url?.slice(1));
  //@ 50 ms on the slow path, 1 ms on the fast one.
  await sleep(slowPaths.has(n) ? 50 : 1);
  response.end("ok");
});
await once(server.listen(PORT, "127.0.0.1"), "listening");

const times: number[] = [];
for (let n = 0; n < 1000; n++) {
  //@ Time each request from the client side, which is what a user feels. fetch keeps one connection open for all of them.
  const start = performance.now();
  const answer = await fetch(`http://127.0.0.1:${PORT}/${n}`);
  await answer.text();
  times.push(performance.now() - start);
}
server.close();

times.sort((a, b) => a - b);
//@ Nearest rank percentile on the sorted times.
const pct = (p: number) => times[Math.max(0, Math.ceil(p * times.length / 100) - 1)];
const ms = (t: number) => `${t.toFixed(1).padStart(6)} ms`;

console.log(`requests ${times.length}, mean ${(times.reduce((sum, t) => sum + t, 0) / times.length).toFixed(1)} ms`);
for (const p of [50, 90, 99, 99.9]) {
  console.log(`p${String(p).padEnd(5)} ${ms(pct(p))}`);
}
console.log(`max    ${ms(pct(100))}`);
console.log(`slow requests: ${times.filter(t => t > 25).length}`);
