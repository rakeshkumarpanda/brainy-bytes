// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-visits.ts (Node.js 22.18 or newer).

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

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
  try {
    const got = bbShow(await test());
    console.log(got === want ? 'PASS ' + call : `FAIL ${call} should give ${want}, it gave ${got}`);
  } catch (problem) {
    console.log('FAIL ' + call + ' stopped with ' + String(problem));
  }
}
async function bbMain() {
  await bbCheck("visits([\"a\", \"a\", \"b\"], 5)", "[[0,\"a\"],[1,\"b\"],[5,\"a\"]]", () => visits(["a", "a", "b"], 5));
  await bbCheck("visits([\"a\", \"a\", \"b\", \"b\", \"c\"], 3)", "[[0,\"a\"],[1,\"b\"],[2,\"c\"],[3,\"a\"],[4,\"b\"]]", () => visits(["a", "a", "b", "b", "c"], 3));
  await bbCheck("visits([\"a\", \"a\"], 1)", "[[0,\"a\"],[1,\"a\"]]", () => visits(["a", "a"], 1));
  await bbCheck("visits([], 5)", "[]", () => visits([], 5));
}
bbMain();
