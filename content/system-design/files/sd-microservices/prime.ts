// 6.8 Monolith to microservices and back
// Program "prime" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node prime.ts (Node.js 22.18 or newer).

// Our own model of the two designs, with invented prices. Only the shape of the result means something.
const STEP = 25, REQUEST = 0.5, MACHINE = 70;           // invented: per million steps, per million store requests, per machine and day
const SECONDS = 86_400;                                 // one day

/** Each second of each stream: some steps of the conductor, one save, one load for each detector. */
function manyParts(streams: number, steps = 4, detectors = 3): [number, number] {
  const n = streams * SECONDS;
  return [n * steps / 1e6 * STEP, n * (1 + detectors) / 1e6 * REQUEST];
}

function oneProcess(streams: number, perMachine = 50): number {
  const machines = Math.ceil(streams / perMachine);     // rounded up
  return machines * MACHINE;
}

const money = (x: number, width: number) => Math.round(x).toLocaleString("en-US").padStart(width);

console.log("streams   steps    store   together   one process");
for (const streams of [1, 10, 100, 1000]) {
  const [a, b] = manyParts(streams);
  console.log(String(streams).padStart(7), money(a, 7), money(b, 8), money(a + b, 10), money(oneProcess(streams), 13));
}

const limit = 800;                                      // invented: steps per second that the account allows
console.log("streams until the limit of the conductor:", Math.floor(limit / 4));
