// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-bmtask.ts (Node.js 22.18 or newer).

type Hit = [page: number, score: number];

function search(pages: string[], question: string, k1 = 1.2, b = 0.75): Hit[] {
  // your code here. Math.round(score * 1000) / 1000 leaves 3 digits
  return [[-1, 0]];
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
  await bbCheck("search([\"red teapot\", \"teapot with red lid and cup\", \"red red red scarf\", \"green tea for two\"], \"red teapot\")", "[[0,1.32],[1,0.872],[2,0.56]]", () => search(["red teapot", "teapot with red lid and cup", "red red red scarf", "green tea for two"], "red teapot"));
  await bbCheck("search([\"a b\", \"a b\"], \"b b\")", "[[0,0.182],[1,0.182]]", () => search(["a b", "a b"], "b b"));
  await bbCheck("search([\"a a a\", \"a b c\"], \"a\", 0, 0.75)", "[[0,0.182],[1,0.182]]", () => search(["a a a", "a b c"], "a", 0, 0.75));
  await bbCheck("search([\"x y\"], \"z\")", "[]", () => search(["x y"], "z"));
  await bbCheck("search([], \"red\")", "[]", () => search([], "red"));
}
bbMain();
