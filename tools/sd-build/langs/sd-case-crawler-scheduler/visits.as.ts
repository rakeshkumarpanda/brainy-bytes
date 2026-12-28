//== starter
function visits(pages: string[], gap: number): [number, string][] {
  // your code here
  return [];
}
//== solution
function visits(pages: string[], gap: number): [number, string][] {
  const left = [...pages], out: [number, string][] = [];
  const rested = new Map<string, number>();
  let now = 0;
  const start = (site: string) => Math.max(now, rested.get(site) ?? 0);      // the second at which it could begin
  while (left.length > 0) {
    let best = 0;
    for (let i = 1; i < left.length; i++) {
      if (start(left[i]) < start(left[best])) best = i;                      // among equals the older page stays
    }
    const [site] = left.splice(best, 1);
    const at = start(site);
    out.push([at, site]);
    rested.set(site, at + gap);
    now = at + 1;
  }
  return out;
}
//== tests
visits(["a", "a", "b"], 5)
visits(["a", "a", "b", "b", "c"], 3)
visits(["a", "a"], 1)
visits([], 5)
