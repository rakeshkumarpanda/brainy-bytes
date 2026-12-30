// 1.3 Latency numbers, percentiles and estimation
// Program "queueing" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node queueing.ts (Node.js 22.18 or newer).

// Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
// time in system W = service time / (1 - utilisation)
const serviceMs = 10;
for (const busy of [0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99]) {
  const w = serviceMs / (1 - busy);
  const percent = `${(100 * busy).toFixed(0)}%`.padStart(4);
  const times = (w / serviceMs).toFixed(0).padStart(4);
  console.log(`${percent} busy -> a request spends ${w.toFixed(0).padStart(6)} ms inside (${times} x the work)`);
}
