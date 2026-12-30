// 1.3 Latency numbers, percentiles and estimation
// Program "fanout" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node fanout.ts (Node.js 22.18 or newer).

// The tail at scale: a request waits for its slowest server.
const q = 0.01;                                 // one server is slow on 1 percent of requests
const percent = (share: number) => `${(100 * share).toFixed(1)}%`.padStart(6);

console.log("servers   plain   with a second try");
for (const n of [1, 10, 50, 100, 500]) {
  const slow = 1 - (1 - q) ** n;                // at least one of n answers is slow
  const hedged = 1 - (1 - q * q) ** n;          // slow only when two servers are slow together
  console.log(`${String(n).padStart(7)}  ${percent(slow)}   ${percent(hedged)}`);
}
