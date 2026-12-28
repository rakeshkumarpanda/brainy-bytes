// 8.5 Design nearby search and ride hailing
// Program "match" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node match.ts (Node.js 22.18 or newer).

// Three riders, three drivers, and the minutes each driver would need. Greedy against the best plan.
const minutes: Record<string, number[]> = { Asha: [2, 3, 9], Bela: [1, 8, 12], Chen: [4, 5, 6] };      // to drivers 0, 1 and 2
const riders = Object.keys(minutes);
const sum = (list: number[]) => list.reduce((a, b) => a + b, 0);

const free = new Set([0, 1, 2]);
const greedy: number[] = [];
for (const r of riders) {                                 // each request is served at once
  const best = [...free].reduce((a, b) => (minutes[r][b] < minutes[r][a] ? b : a));
  free.delete(best);
  greedy.push(minutes[r][best]);
}
console.log("one after the other:", greedy, "sum", sum(greedy), "longest", Math.max(...greedy));

/** Every way to put some things in order. */
function permutations(items: number[]): number[][] {
  if (items.length === 0) return [[]];
  return items.flatMap((first, i) => permutations(items.toSpliced(i, 1)).map((rest) => [first, ...rest]));
}

const plans = permutations([0, 1, 2]).map((plan) => plan.map((driver, i) => minutes[riders[i]][driver]));
const best = plans.reduce((a, b) => (sum(b) < sum(a) ? b : a));             // look at all together
console.log("all together:       ", best, "sum", sum(best), "longest", Math.max(...best));
console.log("plans compared:", plans.length);
