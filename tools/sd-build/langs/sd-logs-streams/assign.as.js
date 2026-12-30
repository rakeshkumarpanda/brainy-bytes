//== starter
function rebalance(old, members, partitions) {
  // your code here
  return Object.fromEntries(members.map(m => [m, []]));
}
//== solution
function rebalance(old, members, partitions) {
  const rising = (a, b) => a - b;
  const base = Math.floor(partitions / members.length), extra = partitions % members.length;
  const plan = {};
  const free = new Set(Array.from({ length: partitions }, (_, p) => p));
  for (const [i, m] of members.entries()) {               // first everybody keeps what fits
    plan[m] = (old[m] ?? []).toSorted(rising).slice(0, base + (i < extra ? 1 : 0));
    for (const p of plan[m]) free.delete(p);
  }
  const rest = [...free];
  for (const [i, m] of members.entries()) {               // and then the free ones are dealt out
    while (plan[m].length < base + (i < extra ? 1 : 0)) plan[m].push(rest.shift());
    plan[m].sort(rising);
  }
  return plan;
}
//== tests
rebalance({}, ["a"], 4)
rebalance({ a: [0, 1, 2, 3] }, ["a", "b"], 4)
rebalance({ a: [0, 1], b: [2, 3] }, ["b"], 4)
rebalance({ a: [0, 1], b: [2, 3] }, ["a", "b", "c"], 4)
rebalance({ a: [0], b: [1] }, ["a", "b", "c"], 2)
rebalance({ a: [0, 3], b: [1, 4], c: [2, 5] }, ["a", "c"], 6)
