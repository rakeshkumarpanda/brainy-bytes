// 8.9 Design a web crawler and a job scheduler
// Assignment: Plan the visits. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-visits.ts (Node.js 22.18 or newer).

function visits(pages: string[], gap: number): [number, string][] {
  // your code here
  return [];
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
