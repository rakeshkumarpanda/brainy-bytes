// 3.6 Partitioning and sharding
// Program "spread" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node spread.ts (Node.js 22.18 or newer).

import { createHash } from "node:crypto";

function h(text: string): number {  // the same text gives the same number on every machine
  return createHash("md5").update(text).digest().readUInt32BE(12);
}

function show(title: string, counts: number[]): void {
  console.log(title.padEnd(34), counts.map(c => String(c).padStart(5)).join(" "));
}

const two = (n: number) => String(n).padStart(2, "0");

// 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
const orders: string[] = [];
for (let m = 0; m < 60; m++) {
  for (let s = 0; s < 60; s++) {
    for (let n = 0; n < (s % 2 ? 5 : 0); n++) orders.push(`2026-12-24 09:${two(m)}:${two(s)} #${n}`);
  }
}
const days = ["2026-12-22", "2026-12-23", "2026-12-24"];  // machine 0 below the first border, and so on
const rangeOf = (key: string) => days.filter(day => key >= day).length;

const byRange = [0, 0, 0, 0], byHash = [0, 0, 0, 0];
for (const key of orders) {
  byRange[rangeOf(key)]++;
  byHash[h(key) % 4]++;
}
console.log(orders.length.toLocaleString("en-US"), "orders of one hour");
show("ranges of the date", byRange);
show("hash of the whole key", byHash);

// a report for one minute: which machines must be asked?
const minute = orders.filter(key => key.startsWith("2026-12-24 09:30"));
console.log("one minute has", minute.length, "orders");
console.log("  ranges: machines", [...new Set(minute.map(rangeOf))].sort());
console.log("  hash:   machines", [...new Set(minute.map(key => h(key) % 4))].sort());

// both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
const shops = Array.from({ length: 40 }, (_, i) => h(`shop-${i}`) % 4);
const load = [0, 0, 0, 0];
orders.forEach((_, i) => load[shops[i % 40]]++);
show("hash of the shop, then the time", load);
console.log("one minute of shop-7: machines", [shops[7]]);
