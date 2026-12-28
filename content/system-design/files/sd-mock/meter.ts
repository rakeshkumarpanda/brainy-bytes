// 8.16 Mock interviews and the final exam
// Program "meter" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node meter.ts (Node.js 22.18 or newer).

// Usage of one customer in March, as it reaches the billing system. Each report has its own id.
type Report = [id: string, used: number, calls: number, came: number];

// (id, day of use, calls, day of arrival). Day 32 is the 1st of April.
const reports: Report[] = [
  ["a1", 3, 4000, 3], ["a2", 9, 2500, 9], ["a2", 9, 2500, 9],            // a2 is sent twice after a timeout
  ["a3", 17, 6000, 17], ["a4", 30, 1500, 32],                            // a4 was stuck for two days
  ["a5", 31, 3000, 31], ["a6", 12, 800, 41], ["a5", 31, 3000, 33],       // a6 comes from a server that was down
];
const PRICE = 2;                                                         // euros for 1,000 calls
const real = 4000 + 2500 + 6000 + 1500 + 3000 + 800;

function bill(reports: Report[], closes: number, byId: boolean): [march: number, later: number] {
  const seen = new Set<string>();
  let march = 0, later = 0;
  for (const [id, , calls, came] of reports) {
    if (byId && seen.has(id)) continue;
    seen.add(id);
    if (came <= closes) march += calls;
    else later += calls;
  }
  return [march, later];
}

const show = (n: number, width: number): string => n.toLocaleString("en-US").padStart(width);
const euros = (calls: number): string => (calls * PRICE / 1000).toFixed(2).padStart(5);

const rules: [string, number, boolean][] = [["count each report", 31, false], ["count each id once", 31, true], ["and wait three days", 34, true]];
for (const [name, closes, byId] of rules) {
  const [march, later] = bill(reports, closes, byId);
  console.log(`${name.padEnd(20)} March ${show(march, 6)} calls, ${euros(march)} euros, after closing ${show(later, 5)}, together ${show(march + later, 6)}`);
}
console.log(`${"really used".padEnd(20)}       ${show(real, 6)} calls, ${euros(real)} euros`);
