// 8.4 Collaborative editing and offline sync
// Assignment: A deletion that was split. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-rewrite.ts (Node.js 22.18 or newer).

type Range = [start: number, length: number];

function rewrite(start: number, length: number, q: number, n: number): Range[] {
  if (q <= start) return [[start + n, length]];
  if (q >= start + length) return [[start, length]];
  const left = q - start;
  return [[start, left], [start + n, length - left]];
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
  await bbCheck("rewrite(5, 3, 2, 4)", "[[9,3]]", () => rewrite(5, 3, 2, 4));
  await bbCheck("rewrite(5, 3, 8, 4)", "[[5,3]]", () => rewrite(5, 3, 8, 4));
  await bbCheck("rewrite(5, 3, 5, 1)", "[[6,3]]", () => rewrite(5, 3, 5, 1));
  await bbCheck("rewrite(5, 3, 6, 2)", "[[5,1],[7,2]]", () => rewrite(5, 3, 6, 2));
  await bbCheck("rewrite(0, 10, 9, 1)", "[[0,9],[1,1]]", () => rewrite(0, 10, 9, 1));
}
bbMain();
