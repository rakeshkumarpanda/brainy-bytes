//@note Math.random cannot start from a seed, so a small generator called mulberry32 makes the random numbers. The same seed gives the same table in every run.
//@varies The random numbers are others than those of Python, so the pauses in the last column are not the ones that the text names. The doubled wait is the same, and here too the three pauses before the fifth try lie between 15 and 27 seconds.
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
