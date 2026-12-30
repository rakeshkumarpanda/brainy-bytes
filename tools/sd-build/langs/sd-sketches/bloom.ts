//@note JavaScript has no hash function for texts that runs in every browser and returns at once, so a small one stands here. It gives two numbers of 32 bits, and these are the a and b of the lesson.
//@varies The hash function is another one than in Python, so the false alarms differ a little. The sizes and the conclusions are the same.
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

class Bloom {
  readonly m: number;
  readonly k: number;
  readonly bits: Uint8Array;

  constructor(keys: number, error: number) {
    this.m = Math.ceil(-keys * Math.log(error) / Math.log(2) ** 2);       // bits
    this.k = Math.max(1, Math.round(this.m / keys * Math.log(2)));  // hash functions
    this.bits = new Uint8Array(Math.floor(this.m / 8) + 1);
  }

  places(key: string): number[] {
    const [a, b] = hash(key);
    return Array.from({ length: this.k }, (_, i) => (a + i * b) % this.m);  // two hashes make as many as we need
  }

  add(key: string): void {
    for (const p of this.places(key)) this.bits[p >> 3] |= 1 << (p & 7);
  }

  has(key: string): boolean {
    return this.places(key).every(p => this.bits[p >> 3] >> (p & 7) & 1);
  }
}

/** How many of the numbers from 0 to n - 1 pass the test? */
function count(n: number, test: (i: number) => boolean): number {
  let hits = 0;
  for (let i = 0; i < n; i++) if (test(i)) hits++;
  return hits;
}

const N = 20_000;
const percent = (x: number, digits: number) => (100 * x).toFixed(digits) + "%";
for (const error of [0.1, 0.01, 0.001]) {
  const f = new Bloom(N, error);
  for (let i = 0; i < N; i++) f.add(`user${i}@example.com`);
  const forgotten = count(N, i => !f.has(`user${i}@example.com`));
  const wrong = count(N, i => f.has(`stranger${i}@example.com`));
  const full = count(f.m, p => (f.bits[p >> 3] >> (p & 7) & 1) === 1) / f.m;
  console.log(`wanted ${percent(error, 1).padStart(6)}: ${(f.m / N).toFixed(1).padStart(4)} bits a key, ${String(f.k).padStart(2)} hashes, `
    + `${(f.bits.length / 1000).toFixed(1).padStart(4)} KB, ${percent(full, 0)} full, forgotten ${forgotten}, false alarms ${percent(wrong / N, 2)}`);
}

const f = new Bloom(N, 0.01);  // the same filter, and far more keys than planned
for (let n = 1; n <= 4 * N; n++) {
  f.add(`user${n}@example.com`);
  if (n % N === 0) {
    const wrong = count(5000, i => f.has(`stranger${i}@example.com`));
    console.log(`${n.toLocaleString("en-US")} keys in a filter for 20,000: false alarms ${percent(wrong / 5000, 1)}`);
  }
}
