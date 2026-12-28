//== starter
function visits(pages, gap) {
  // your code here
  return [];
}
//== solution
function visits(pages, gap) {
  const left = [...pages], out = [];
  const rested = new Map();
  let now = 0;
  const start = (site) => Math.max(now, rested.get(site) ?? 0);      // the second at which it could begin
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
