// 3.6 Partitioning and sharding
// Program "ring" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node ring.ts (Node.js 22.18 or newer).

import { createHash } from "node:crypto";

function h(text: string): number {
  return createHash("md5").update(text).digest().readUInt32BE(12);
}

/** The first index whose value is larger than x. */
function bisectRight(sorted: number[], x: number): number {
  let low = 0, high = sorted.length;
  while (low < high) {
    const middle = (low + high) >>> 1;
    if (sorted[middle] <= x) low = middle + 1;
    else high = middle;
  }
  return low;
}

class Ring {
  readonly ring: { place: number; node: string }[] = [];
  readonly places: number[];

  constructor(nodes: string[], points: number) {
    for (const node of nodes) {
      for (let i = 0; i < points; i++) this.ring.push({ place: h(`${node}/${i}`), node });
    }
    this.ring.sort((a, b) => a.place - b.place);
    this.places = this.ring.map(point => point.place);
  }

  /** Walk clockwise from the key and take the first different machines. */
  owners(key: string, copies = 1): string[] {
    const found: string[] = [];
    for (let i = bisectRight(this.places, h(key)); found.length < copies; i++) {
      const { node } = this.ring[i % this.ring.length];
      if (!found.includes(node)) found.push(node);
    }
    return found;
  }
}

/** How often each value occurs. */
function count(values: string[]): Record<string, number> {
  const counts: Record<string, number> = {};
  for (const value of values) counts[value] = (counts[value] ?? 0) + 1;
  return counts;
}

const keys = Array.from({ length: 20_000 }, (_, i) => `user:${i}`);
const old = ["n1", "n2", "n3", "n4", "n5"], larger = [...old, "n6"];
const percent = (part: number) => (100 * part / keys.length).toFixed(1).padStart(5) + "%";
console.log(`hash modulo:      ${percent(keys.filter(k => h(k) % 5 !== h(k) % 6).length)} of the keys move`);
for (const points of [1, 16, 256]) {
  const a = new Ring(old, points), b = new Ring(larger, points);
  const moves = keys.map(k => ({ from: a.owners(k)[0], to: b.owners(k)[0] }));
  const gone = moves.filter(move => move.from !== move.to);
  const fullest = Math.max(...Object.values(count(moves.map(move => move.from))));
  console.log(`${String(points).padStart(3)} points each:  ${percent(gone.length)} move,`,
    `all of them to n6: ${gone.every(move => move.to === "n6")},`,
    `fullest / average = ${(fullest / (keys.length / 5)).toFixed(2)},`,
    `given by ${new Set(gone.map(move => move.from)).size} machines`);
}

const ring = new Ring(old, 256);
console.log("three copies of user:7 are on", ring.owners("user:7", 3));
const without = new Ring(old.filter(node => node !== "n2"), 256);
const heirs = count(keys.filter(k => ring.owners(k)[0] === "n2").map(k => without.owners(k)[0]).sort());
console.log("n2 fails, its keys go to", heirs);
