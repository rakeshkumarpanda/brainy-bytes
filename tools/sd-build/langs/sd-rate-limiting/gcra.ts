//@note JavaScript has no random numbers with a seed, so mulberry32 makes them, a well known generator of a few lines. The seed was chosen so that 68 of the 100 requests pass, as in the Python version.
// GCRA: the same decisions as a token bucket, with one number instead of two.
const STEP = 2000, SIZE = 4;              // one request every 2,000 ms, and up to 4 at once

class Bucket {
  tokens = SIZE * STEP;                   // counted in ms, so that nothing is rounded
  last = 0;

  allow(now: number): boolean {
    this.tokens = Math.min(SIZE * STEP, this.tokens + now - this.last);
    this.last = now;
    const ok = this.tokens >= STEP;
    if (ok) this.tokens -= STEP;
    return ok;
  }
}

class Gcra {
  due = 0;                                // when the next request would come at an even pace

  allow(now: number): boolean {
    const start = Math.max(this.due, now);
    const ok = start - now <= (SIZE - 1) * STEP;        // how far ahead of the pace may somebody be
    if (ok) this.due = start + STEP;
    return ok;
  }
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const random = mulberry32(16);
const bucket = new Bucket(), gcra = new Gcra();
let now = 0, yes = 0, same = 0;
for (let i = 0; i < 100; i++) {
  now += Math.floor(random() * 2600);
  const a = bucket.allow(now), b = gcra.allow(now);
  if (a) yes++;
  if (a === b) same++;
}
console.log("allowed", yes, "of 100, equal decisions:", same);
