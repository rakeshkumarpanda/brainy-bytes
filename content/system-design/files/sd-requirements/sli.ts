// 1.4 Requirements, availability and scalability
// Program "sli" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node sli.ts (Node.js 22.18 or newer).

// One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.
const week = {
  Mon: [1_000_000, 180, 120], Tue: [1_000_000, 150, 100], Wed: [1_000_000, 210, 190],
  Thu: [1_000_000, 2_600, 500], Fri: [1_000_000, 200, 150], Sat: [1_000_000, 110, 90],
  Sun: [1_000_000, 170, 130],
};
const slo = 0.999;                                      // 99.9 percent of requests must be good

const percent = (share: number, digits: number): string => (share * 100).toFixed(digits) + "%";
const thousands = (n: number): string => Math.round(n).toLocaleString("en-US");

const total = Object.values(week).reduce((sum, [requests]) => sum + requests, 0);
const budget = total * (1 - slo);                       // bad requests we may have in this week
console.log(`budget for the week: ${thousands(budget)} bad requests out of ${thousands(total)}`);
let used = 0;
for (const [name, [requests, failed, slow]] of Object.entries(week)) {
  const bad = failed + slow;
  used += bad;
  console.log(`${name}  SLI ${percent(1 - bad / requests, 3)}   used ${percent(bad / budget, 1).padStart(5)} today, ${percent(used / budget, 1).padStart(6)} so far`);
}
console.log(`SLI of the week ${percent(1 - used / total, 3)}, budget left ${thousands(budget - used)} requests`);
