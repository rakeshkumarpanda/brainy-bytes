// 1.4 Requirements, availability and scalability
// Program "chain" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node chain.ts (Node.js 22.18 or newer).

// Availability of parts in a row, of copies side by side, and of copies that share a cause of failure.
function inARow(parts: number[]): number {
  return parts.reduce((total, a) => total * a, 1);      // every part must be up
}

function copies(a: number, n: number): number {
  return 1 - (1 - a) ** n;                              // down only when all n are down
}

function copiesWithSharedCause(a: number, n: number, shared: number): number {
  const down = 1 - a;
  const common = down * shared;                         // this share of the failures hits all copies together
  const alone = down - common;
  return 1 - (common + alone ** n);
}

const HOURS = 365 * 24;
function show(name: string, a: number): void {
  const down = ((1 - a) * HOURS).toFixed(2).padStart(6);
  console.log(`${name.padEnd(34)} ${(a * 100).toFixed(4)}%   down ${down} hours a year`);
}

const one = 0.999;
show("one part", one);
show("three parts in a row", inARow([one, one, one]));
show("three parts, two copies of each", inARow(Array(3).fill(copies(one, 2))));
show("one part, two copies", copies(one, 2));
show("two copies, 10% shared failures", copiesWithSharedCause(one, 2, 0.10));
