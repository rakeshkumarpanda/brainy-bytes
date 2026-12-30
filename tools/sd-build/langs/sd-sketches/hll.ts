//@note JavaScript has no hash function for texts that runs in every browser and returns at once, so a small one stands here. It gives two numbers of 32 bits. The first one chooses the register, and in the second one Math.clz32 counts the zeros before the first 1.
//@varies The hash function is another one than in Python, so the errors are other ones. The seed is chosen so that they are of a similar size.
/** Two hashes of 32 bits for a text. Every seed gives another pair of hash functions. */
function hash(text: string, seed = 893): [number, number] {
  let a = 0xdeadbeef ^ seed, b = 0x41c6ce57 ^ seed;
  for (let i = 0; i < text.length; i++) {
    a = Math.imul(a ^ text.charCodeAt(i), 2654435761);
    b = Math.imul(b ^ text.charCodeAt(i), 1597334677);
  }
  a = Math.imul(a ^ (a >>> 16), 2246822507) ^ Math.imul(b ^ (b >>> 13), 3266489909);
  b = Math.imul(b ^ (b >>> 16), 2246822507) ^ Math.imul(a ^ (a >>> 13), 3266489909);
  return [a >>> 0, b >>> 0];
}

class HyperLogLog {
  readonly b: number;
  readonly m: number;
  reg: Uint8Array;

  constructor(bits: number) {
    this.b = bits;
    this.m = 1 << bits;
    this.reg = new Uint8Array(this.m);
  }

  add(item: string): void {
    const [first, rest] = hash(item);
    const i = first >>> (32 - this.b);  // the first b bits choose the register
    const rank = Math.clz32(rest) + 1;  // place of the first 1 in the rest
    this.reg[i] = Math.max(this.reg[i], rank);
  }

  count(): number {
    const a = 0.7213 / (1 + 1.079 / this.m);
    let sum = 0, empty = 0;
    for (const r of this.reg) {
      sum += 2 ** -r;
      if (r === 0) empty++;
    }
    const e = a * this.m ** 2 / sum;
    return Math.round(e <= 2.5 * this.m && empty > 0 ? this.m * Math.log(this.m / empty) : e);
  }

  merge(other: HyperLogLog): HyperLogLog {
    const both = new HyperLogLog(this.b);
    both.reg = this.reg.map((r, i) => Math.max(r, other.reg[i]));
    return both;
  }
}

function signed(x: number): string {
  return ((x < 0 ? "-" : "+") + Math.abs(100 * x).toFixed(2) + "%").padStart(7);
}

for (const bits of [7, 11, 14]) {
  const h = new HyperLogLog(bits), line: string[] = [];
  let done = 0;
  for (const n of [100, 1_000, 10_000, 100_000]) {
    for (; done < n; done++) h.add(`visitor${done}`);
    line.push(signed((h.count() - n) / n));
  }
  const normal = (104 / Math.sqrt(h.m)).toFixed(2);
  console.log(`${h.m.toLocaleString("en-US").padStart(6)} registers, normal error ${normal}%:  off by ${line.join(" ")}`);
}

const monday = new HyperLogLog(11), tuesday = new HyperLogLog(11);
for (let i = 0; i < 30_000; i++) {
  monday.add(`visitor${i}`);
  tuesday.add(`visitor${i + 20_000}`);  // 10,000 came on both days
}
console.log("monday", monday.count(), " tuesday", tuesday.count(), " both days together", monday.merge(tuesday).count(), "(truth 50000)");
for (let i = 0; i < 30_000; i++) monday.add(`visitor${i}`);
console.log("all of monday's visitors once more:", monday.count());
