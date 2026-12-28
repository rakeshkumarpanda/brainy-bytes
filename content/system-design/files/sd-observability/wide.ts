// 7.1 Observability: seeing inside a running system
// Program "wide" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node wide.ts (Node.js 22.18 or newer).

// The same eight requests, once as sentences and once as events with fields.
const sentences = [
  "order 71 done", "order 72 done", "could not finish order 73", "order 74 done",
  "ERROR order 75", "order 76 done", "order 77 done", "payment refused for 78",
];
type Row = [order: number, status: number, ms: number, version: string, country: string, trace: string];
const rows: Row[] = [
  [71, 200, 80, "v41", "DE", "a1"], [72, 200, 95, "v41", "IN", "b7"], [73, 500, 31, "v42", "IN", "c2"],
  [74, 200, 88, "v41", "US", "d9"], [75, 500, 29, "v42", "DE", "e4"], [76, 200, 90, "v41", "IN", "f0"],
  [77, 200, 85, "v42", "US", "a8"], [78, 500, 33, "v42", "IN", "b3"],
];
const events = rows.map(([order, status, ms, version, country, trace]) => ({ order, status, ms, version, country, trace }));

console.log("sentences with the word error:", sentences.filter((s) => s.toLowerCase().includes("error")).length);
const bad = events.filter((e) => e.status >= 500);
console.log("events with status 500       :", bad.length);

for (const field of ["version", "country"] as const) {
  console.log("failures by", field);
  for (const value of [...new Set(events.map((e) => e[field]))].sort()) {
    const group = events.filter((e) => e[field] === value);
    console.log(`  ${value}: ${group.filter((e) => bad.includes(e)).length} of ${group.length}`);
  }
}
console.log("traces to open:", bad.map((e) => e.trace));
