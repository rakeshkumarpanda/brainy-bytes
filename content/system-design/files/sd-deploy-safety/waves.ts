// 7.3 Changing code and settings safely
// Program "waves" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node waves.ts (Node.js 22.18 or newer).

// A release walks through 24 cells. How many people meet a fault that shows itself only after some hours?
const cells = 24;

type Plan = { name: string; waves: number[]; firstBake: number; bake: number };

/** Says how many cells were reached and after how many hours, until we stop or until the journey is over. */
function walk({ waves, firstBake, bake }: Plan, showsAfter: number): { reached: number; hours: number } {
  let clock = 0, reached = 0;
  for (const [i, size] of waves.entries()) {
    reached += size;
    const wait = i === 0 ? firstBake : bake;
    if (clock + wait >= showsAfter) {                 // the first cell has been running since hour 0
      return { reached, hours: showsAfter };
    }
    clock += wait;
  }
  return { reached, hours: clock };
}

const plans: Plan[] = [
  { name: "all cells at once     ", waves: [24], firstBake: 0, bake: 0 },
  { name: "waves, 1 h between    ", waves: [1, 1, 2, 4, 8, 8], firstBake: 1, bake: 1 },
  { name: "waves, 12 h then 4 h  ", waves: [1, 1, 2, 4, 8, 8], firstBake: 12, bake: 4 },
];
console.log("plan                    journey   fault shows after:  1 h      6 h      20 h");
for (const plan of plans) {
  const journey = walk(plan, Infinity).hours;
  const cellsHit = [1, 6, 20].map(hours => `${String(walk(plan, hours).reached).padStart(3)}/${cells}`);
  console.log(`${plan.name}  ${String(journey).padStart(4)} h                      ${cellsHit.join("   ")}`);
}
