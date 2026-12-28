//== starter
function violations(history) {
  // your code here
  return [];
}
//== solution
function violations(history) {
  const bad = [];
  for (const [kind, version, start, end] of history) {
    if (kind !== "read") continue;
    const tooOld = history.some(([, v, , e]) => e < start && v > version);
    const fromFuture = history.some(([k, v, s]) => k === "write" && v === version && s > end);
    if (tooOld || fromFuture) bad.push(start);
  }
  return bad.sort((a, b) => a - b);
}
//== tests
violations([["write", 1, 0, 6], ["read", 1, 2, 4], ["read", 0, 5, 8]])
violations([["write", 1, 0, 6], ["read", 1, 2, 4], ["read", 0, 3, 8]])
violations([["write", 1, 0, 2], ["read", 0, 3, 4], ["write", 2, 5, 9], ["read", 1, 6, 7]])
violations([["read", 1, 0, 1], ["write", 1, 2, 3]])
violations([["write", 1, 0, 2], ["write", 2, 3, 9], ["read", 2, 4, 5], ["read", 1, 6, 7], ["read", 1, 8, 10]])
