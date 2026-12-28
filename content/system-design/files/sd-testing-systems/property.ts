// 6.9 Testing distributed systems
// Program "property" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node property.ts (Node.js 22.18 or newer).

// A small tester for properties. It invents inputs, and when one fails it looks for the simplest one that still fails.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

type Case = [cents: number, people: number];
type Split = (...bill: Case) => number[];

function split(cents: number, people: number): number[] {       // the code under test: share a bill
  return Array(people).fill(Math.floor(cents / people));
}

function splitFair(cents: number, people: number): number[] {
  const part = Math.floor(cents / people), rest = cents % people;
  return [...Array(rest).fill(part + 1), ...Array(people - rest).fill(part)];
}

function nothingLost(f: Split, bill: Case): boolean {           // the property, true for every bill
  const parts = f(...bill);
  const sum = parts.reduce((a, b) => a + b, 0);
  return sum === bill[0] && Math.max(...parts) - Math.min(...parts) <= 1;
}

function* simpler([cents, people]: Case): Generator<Case> {
  for (const c of [0, Math.floor(cents / 2), cents - 1]) {
    if (0 <= c && c < cents) yield [c, people];
  }
  for (const p of [Math.floor(people / 2), people - 1]) {
    if (1 <= p && p < people) yield [cents, p];
  }
}

function hunt(f: Split, runs = 100, seed = 8): string {
  const random = mulberry32(seed);
  const between = (low: number, high: number) => low + Math.floor(random() * (high - low + 1));
  for (let i = 1; i <= runs; i++) {
    let bill: Case = [between(0, 100_000), between(1, 20)];
    if (nothingLost(f, bill)) continue;
    console.log(`  try ${i}: fails for (${bill.join(", ")})`);
    let steps = 0;
    for (;;) {
      const next = [...simpler(bill)].find((s) => !nothingLost(f, s));
      if (!next) return `simplest case after ${steps} steps: (${bill.join(", ")}) gives [${f(...bill).join(", ")}]`;
      bill = next;
      steps++;
    }
  }
  return `${runs} bills, no failure`;
}

console.log("two examples by hand:", split(100, 4), split(90, 3));
console.log("split:");
console.log(" ", hunt(split));
console.log("split_fair:");
console.log(" ", hunt(splitFair));
