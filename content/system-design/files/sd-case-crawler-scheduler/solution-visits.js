// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-visits.js (Node.js 22 or newer).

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

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
