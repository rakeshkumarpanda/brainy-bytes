//@note A small hash function stands in the program, because JavaScript has none for texts that runs in every browser and returns at once. The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The hash function and the random numbers are others than those of Python, so the counts differ a little and the conclusions are the same.
/** Two hashes of 32 bits for a text. Every seed gives another pair of hash functions. */
function hash(text: string, seed = 1): [number, number] {
  let a = 0xdeadbeef ^ seed, b = 0x41c6ce57 ^ seed;
  for (let i = 0; i < text.length; i++) {
    a = Math.imul(a ^ text.charCodeAt(i), 2654435761);
    b = Math.imul(b ^ text.charCodeAt(i), 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return [a >>> 0, b >>> 0];
}

class CountMin {
  readonly w: number;
  readonly d: number;
  readonly rows: Uint32Array[];

  constructor(share: number, chance: number) {
    this.w = Math.ceil(Math.E / share);
    this.d = Math.ceil(Math.log(1 / chance));
    this.rows = Array.from({ length: this.d }, () => new Uint32Array(this.w));
  }

  places(key: string): number[] {
    const [a, b] = hash(key);
    return this.rows.map((_, i) => (a + i * b) % this.w);
  }

  /** Count the key and return the new estimate. */
  add(key: string): number {
    const places = this.places(key);
    return Math.min(...this.rows.map((row, i) => ++row[places[i]]));
  }

  count(key: string): number {
    const places = this.places(key);
    return Math.min(...this.rows.map((row, i) => row[places[i]]));
  }
}

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

// 200,000 views of 50,000 videos. Video number i is chosen with the weight 1 / (i + 1).
const random = mulberry32(1);
const sums: number[] = [];  // the sum of all weights up to each video
for (let i = 0, sum = 0; i < 50_000; i++) sums.push(sum += 1 / (i + 1));

/** The first video whose sum is larger than x, found by halving. */
function place(x: number): number {
  let low = 0, high = sums.length - 1;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (sums[middle] <= x) low = middle + 1;
    else high = middle;
  }
  return low;
}

const sketch = new CountMin(0.001, 0.01), truth = new Map<string, number>(), top = new Map<string, number>();
const smallest = () => [...top].reduce((a, b) => (b[1] < a[1] ? b : a));
for (let i = 0; i < 200_000; i++) {
  const key = `video${place(random() * sums[sums.length - 1])}`;
  truth.set(key, (truth.get(key) ?? 0) + 1);
  const n = sketch.add(key);
  if (top.has(key) || top.size < 10) {
    top.set(key, n);
  } else if (n > smallest()[1]) {  // push out the smallest of the ten
    top.delete(smallest()[0]);
    top.set(key, n);
  }
}

const comma = (n: number) => n.toLocaleString("en-US");
const byCount = (counts: Map<string, number>) => [...counts].sort((a, b) => b[1] - a[1]);
console.log(`${sketch.d} rows of ${sketch.w}: ${comma(sketch.d * sketch.w)} counters for ${comma(truth.size)} different videos`);
for (const [key, n] of byCount(top).slice(0, 5)) {
  console.log(`  ${key.padEnd(8)} sketch ${comma(n).padStart(6)}  truth ${comma(truth.get(key)!).padStart(6)}`);
}
console.log("of the ten real favourites it found", byCount(truth).slice(0, 10).filter(([key]) => top.has(key)).length);
const errors = [...truth].map(([key, n]) => sketch.count(key) - n);
const largest = errors.reduce((a, b) => Math.max(a, b)), average = errors.reduce((a, b) => a + b) / errors.length;
console.log(`never too low: ${errors.every(e => e >= 0)}, average surplus ${average.toFixed(1)}, largest ${largest}`);
const kept = 100 * errors.filter(e => e <= 200).length / errors.length;
console.log(`promised: at most 200 too much in 99% of the cases. kept for ${kept.toFixed(3)}%`);
const rare = [...truth].find(([, n]) => n === 1)![0];
console.log("a video that was seen once: the sketch says", sketch.count(rare));
