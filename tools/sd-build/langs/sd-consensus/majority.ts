//@note JavaScript has no ready function for combinations like itertools in Python, so the program builds the groups itself with a short recursive function.
// Why a majority? Two groups of more than half always share a member.
/** All groups of this size: those with the first member, and then those without it. */
function groups(members: string, size: number): string[] {
  if (size === 0) return [""];
  if (members.length < size) return [];
  const rest = members.slice(1);
  return [...groups(rest, size - 1).map(g => members[0] + g), ...groups(rest, size)];
}

function alwaysMeet(size: number): boolean {
  const all = groups("ABCDE", size);
  return all.every(a => all.every(b => [...a].some(member => b.includes(member))));
}

for (let size = 1; size <= 5; size++) {
  console.log(`groups of ${size} out of 5: any two share a member:`, alwaysMeet(size));
}

/** How many groups of k can be made out of n? */
function comb(n: number, k: number): number {
  let count = 1;
  for (let i = 1; i <= k; i++) count = count * (n - k + i) / i;
  return count;
}

console.log();
const down = 0.01;                             // each machine is down 1 percent of the time
console.log("machines   majority   may fail   no majority available");
for (const n of [1, 2, 3, 4, 5, 7]) {
  const need = Math.floor(n / 2) + 1;
  let bad = 0;
  //@ No majority is left when k machines are down and fewer than need are running.
  for (let k = n - need + 1; k <= n; k++) bad += comb(n, k) * down ** k * (1 - down) ** (n - k);
  const cells = [String(n).padStart(8), String(need).padStart(10), String(n - need).padStart(10)];
  console.log(cells.join(" ") + "   " + ((bad * 100).toFixed(6) + "%").padStart(10));
}
