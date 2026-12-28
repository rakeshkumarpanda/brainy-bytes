// 1.3 Latency numbers, percentiles and estimation
// Program "latency" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node latency.ts (Node.js 22.18 or newer).

// Peter Norvig's approximate timings, and the same numbers if 1 nanosecond lasted 1 second.
const table: [string, number][] = [
  ["L1 cache read", 0.5], ["main memory read", 100], ["send 2 KB over 1 Gbps", 20_000],
  ["read 1 MB from memory", 250_000], ["disk seek", 8_000_000],
  ["read 1 MB from disk", 20_000_000], ["US to Europe and back", 150_000_000],
];

const units: [string, number][] = [["years", 31_536_000], ["days", 86_400], ["hours", 3_600], ["minutes", 60]];

function human(seconds: number): string {
  for (const [unit, size] of units) {
    if (seconds >= size) return `${(seconds / size).toFixed(1)} ${unit}`;
  }
  return `${seconds.toFixed(1)} seconds`;
}

for (const [name, ns] of table) {
  console.log(`${name.padEnd(24)} ${ns.toLocaleString("en-US").padStart(13)} ns   like ${human(ns)}`);
}
