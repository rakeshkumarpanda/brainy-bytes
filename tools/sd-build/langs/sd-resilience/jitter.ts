//@note The function Math.random cannot be given a seed, so the program has a small generator of its own, mulberry32. With it every run shows the same numbers.
//@varies The random numbers are not those of Python, so the largest crowd in the last line is a little different.
// 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(7);

function arrivals(pause: (attempt: number) => number): Map<number, number> {
  const buckets = new Map<number, number>();
  for (let client = 0; client < 1000; client++) {
    let t = 0;
    for (let attempt = 0; attempt < 4; attempt++) {
      t += pause(attempt);
      const bucket = Math.floor(t / 100);
      buckets.set(bucket, (buckets.get(bucket) ?? 0) + 1);
    }
  }
  return buckets;
}

const ways: Record<string, (attempt: number) => number> = {
  "always 1 second": () => 1000,
  "1, 2, 4, 8 seconds": (a) => 1000 * 2 ** a,
  "the same with chance": (a) => random() * 1000 * 2 ** a,
};
for (const [name, pause] of Object.entries(ways)) {
  const b = arrivals(pause);
  const crowd = Math.max(...b.values());
  const last = Math.max(...b.keys()) / 10;
  console.log(`${name.padEnd(22)} largest crowd in 100 ms: ${String(crowd).padStart(5)}   last arrival after ${last.toFixed(0)} s`);
}
