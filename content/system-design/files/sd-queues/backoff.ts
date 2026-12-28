// 2.5 Queues and async work
// Program "backoff" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node backoff.ts (Node.js 22.18 or newer).

// How long to wait before the next try: fixed, doubled, and doubled with full jitter.
let state = 3;                                    // the seed

function random(): number {                       // mulberry32: a number from 0 up to 1
  state = (state + 0x6d2b79f5) | 0;
  let t = Math.imul(state ^ (state >>> 15), 1 | state);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
  return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
}

const base = 2, cap = 60;                         // seconds

function doubled(attempt: number): number {
  return Math.min(cap, base * 2 ** attempt);
}

console.log("try   doubled wait   three messages with full jitter");
for (let attempt = 0; attempt < 7; attempt++) {
  const waits = [1, 2, 3].map(() => (random() * doubled(attempt)).toFixed(1));
  console.log(`${String(attempt + 1).padStart(3)}   ${String(doubled(attempt)).padStart(6)} s        [${waits.join(", ")}]`);
}
