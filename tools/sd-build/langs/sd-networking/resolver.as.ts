//== starter
function upstreamQueries(lookups: [number, string][], ttl: number): number {
  // your code here. Every lookup is a pair of the second and the name
  return -1;
}
//== solution
function upstreamQueries(lookups: [number, string][], ttl: number): number {
  const expires = new Map<string, number>();
  let count = 0;
  for (const [t, name] of lookups) {
    if (t < (expires.get(name) ?? -1)) continue;
    expires.set(name, t + ttl);
    count++;
  }
  return count;
}
//== tests
upstreamQueries([[0, "a"], [1, "a"], [3, "b"], [4, "a"], [6, "a"], [7, "b"], [12, "a"]], 5)
upstreamQueries([[0, "a"], [59, "a"], [60, "a"]], 60)
upstreamQueries([], 30)
upstreamQueries([[0, "x"], [0, "y"], [0, "x"]], 1)
