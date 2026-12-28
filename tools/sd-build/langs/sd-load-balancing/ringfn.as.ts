//== starter
type Point = [at: number, server: string];

function owner(ring: Point[], position: number): string | null {
  // your code here
  return "?";
}
//== solution
type Point = [at: number, server: string];

function owner(ring: Point[], position: number): string | null {
  if (ring.length === 0) return null;
  const sorted = [...ring].sort((a, b) => a[0] - b[0]);            // by number, and the list of the caller stays as it is
  const next = sorted.find(([at]) => at >= position) ?? sorted[0];   // nothing found: over the top of the ring
  return next[1];
}
//== tests
owner([[50, "A"], [150, "B"], [300, "C"]], 60)
owner([[300, "C"], [50, "A"], [150, "B"]], 150)
owner([[50, "A"], [150, "B"], [300, "C"]], 310)
owner([], 5)
