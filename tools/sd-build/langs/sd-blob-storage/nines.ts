//@note JavaScript has no ready function for the number of combinations, so choose() calculates it. The method toExponential writes 2e-6, and short() makes it 2e-06 so that the columns stay straight.
// How likely is it to lose one object in a year? All disks fail independently here, which is too kind.
const FAIL = 0.02;                                      // 2 of 100 disks die in a year

// In how many ways can k things be picked out of n?
function choose(n: number, k: number): number {
  let ways = 1;
  for (let i = 1; i <= k; i++) ways = ways * (n - k + i) / i;
  return ways;
}

function loss(pieces: number, mayLose: number, repairHours: number): number {
  const window = FAIL * repairHours / 8760;             // chance that one given disk dies during a repair
  const first = pieces * FAIL;                          // some disk of the group dies first
  return first * choose(pieces - 1, mayLose) * window ** mayLose;
}

const short = (x: number): string => x.toExponential(0).replace(/-(\d)$/, "-0$1");

const plans: [name: string, pieces: number, mayLose: number, space: number][] = [
  ["one copy", 1, 0, 1.0], ["two copies", 2, 1, 2.0], ["three copies", 3, 2, 3.0],
  ["4 + 2 pieces", 6, 2, 1.5], ["10 + 4 pieces", 14, 4, 1.4],
];
console.log("way to store     space  repair 1 day  repair 1 hour");
for (const [name, pieces, mayLose, space] of plans) {
  const day = loss(pieces, mayLose, 24), hour = loss(pieces, mayLose, 1);
  const nines = Math.trunc(-Math.log10(day));
  console.log(`${name.padEnd(16)} ${space.toFixed(1).padStart(5)}  ${short(day).padStart(12)}  ${short(hour).padStart(13)}   about ${nines} nines`);
}
