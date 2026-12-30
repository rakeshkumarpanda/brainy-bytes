// 7.5 Several regions and disaster recovery
// Program "spare" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node spare.ts (Node.js 22.18 or newer).

// How full may each region be, so that the others can carry its customers when it is gone?
const total = 900;                  // requests per second of the whole shop, in hundreds

const cell = (x: number, width: number): string => x.toFixed(0).padStart(width);

console.log("regions   load each   room each needs   bought in all   idle on a normal day");
for (const n of [2, 3, 4, 6]) {
  const normal = total / n;
  const needed = total / (n - 1);   // one region is gone, the rest shares everything
  const bought = needed * n;
  console.log(`${cell(n, 4)}      ${cell(normal, 7)}      ${cell(needed, 9)}       ${cell(bought, 9)}`
    + `          ${cell(100 * (1 - total / bought), 7)}%`);
}
