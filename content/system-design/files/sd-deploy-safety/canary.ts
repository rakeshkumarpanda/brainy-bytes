// 7.3 Changing code and settings safely
// Program "canary" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node canary.ts (Node.js 22.18 or newer).

// How long must the canary sing before we may believe it?
const traffic = 100;                  // requests per second for the whole service
const usual = 0.005;                  // 0.5 percent fail also on good days

/** Requests until the surplus of errors is three times as large as the usual scatter. */
function needed(bad: number): number {
  return Math.ceil(9 * usual * (1 - usual) / (bad - usual) ** 2);
}

const fixed = (x: number, digits: number, width: number): string => x.toFixed(digits).padStart(width);

console.log("new version   needs      1 % canary   5 % canary  25 % canary   extra errors until then");
for (const bad of [0.05, 0.02, 0.01, 0.007]) {
  const n = needed(bad);
  const minutes = [0.01, 0.05, 0.25].map(share => n / (traffic * share) / 60);
  console.log(`${fixed(100 * bad, 1, 5)}%   ${n.toLocaleString("en-US").padStart(8)} req`
    + minutes.map(m => `${fixed(m, 1, 9)} min`).join("") + fixed(n * (bad - usual), 0, 12));
}

const n = 200;
console.log(`\nin ${n} requests of a healthy version we expect ${(n * usual).toFixed(0)} error, `
  + `give or take ${Math.sqrt(n * usual).toFixed(0)}`);
