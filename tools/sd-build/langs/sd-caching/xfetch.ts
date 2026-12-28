//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so an average can differ by 0.1 s and the share that is too late by one or two percent. The conclusion is the same.
// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(4);
//@ The page takes half a second to build.
const delta = 0.5;
const perSecond = 100;           // readers per second

function firstRenewal(beta: number): number {
  let t = -10;                   // seconds before the expiry at 0
  while (t < 0) {
    //@ The rule of XFetch. The logarithm of a number below 1 is negative, so the clock seems to run ahead.
    if (t - delta * beta * Math.log(random()) >= 0) return -t;
    t += 1 / perSecond;
  }
  return 0;
}

for (const beta of [0.5, 1, 2]) {
  const early = Array.from({ length: 500 }, () => firstRenewal(beta));
  //@ Too late means: the renewal began, but there was less than half a second left to finish it.
  const late = early.filter(e => e < delta).length / early.length;
  const average = early.reduce((sum, e) => sum + e, 0) / early.length;
  console.log(`beta ${beta}: first renewal ${average.toFixed(1)} s before the end on average, too late in ${Math.round(late * 100)}% of the cases`);
}
