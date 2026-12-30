// 2.7 Search and typeahead
// Assignment: Write BM25 and sort the pages. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-bmtask.ts (Node.js 22.18 or newer).

type Hit = [page: number, score: number];

function search(pages: string[], question: string, k1 = 1.2, b = 0.75): Hit[] {
  const texts = pages.map((page) => page.split(" "));
  const average = texts.reduce((sum, t) => sum + t.length, 0) / texts.length;
  const scores = texts.map(() => 0);
  for (const word of new Set(question.split(" "))) {    // a Set, so every word counts once
    const n = texts.filter((t) => t.includes(word)).length;
    const idf = Math.log(1 + (texts.length - n + 0.5) / (n + 0.5));
    texts.forEach((t, i) => {
      const f = t.filter((w) => w === word).length;
      if (f > 0) scores[i] += idf * f * (k1 + 1) / (f + k1 * (1 - b + b * t.length / average));
    });
  }
  return scores
    .map((score, i): Hit => [i, Math.round(score * 1000) / 1000])
    .filter(([, score]) => score > 0)
    .sort((x, y) => y[1] - x[1] || x[0] - y[0]);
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
