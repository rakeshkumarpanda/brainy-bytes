// 8.5 Design nearby search and ride hailing
// Assignment: The cells that a circle may touch. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cells.ts (Node.js 22.18 or newer).

function cells(x: number, y: number, r: number, size: number): [number, number][] {
  const cell = (value: number) => Math.floor(Math.max(0, value) / size);
  const out: [number, number][] = [];
  for (let i = cell(x - r); i <= cell(x + r); i++) {
    for (let j = cell(y - r); j <= cell(y + r); j++) out.push([i, j]);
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
  await bbCheck("cells(49, 45, 15, 25)", "[[1,1],[1,2],[2,1],[2,2]]", () => cells(49, 45, 15, 25));
  await bbCheck("cells(12, 12, 5, 25)", "[[0,0]]", () => cells(12, 12, 5, 25));
  await bbCheck("cells(49, 45, 25, 10).length", "36", () => cells(49, 45, 25, 10).length);
  await bbCheck("cells(2, 2, 5, 25)", "[[0,0]]", () => cells(2, 2, 5, 25));
}
bbMain();
