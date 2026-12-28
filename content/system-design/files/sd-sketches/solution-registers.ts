// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Count with registers. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-registers.ts (Node.js 22.18 or newer).

function add(regs: number[], bits: string, b: number): number[] {
  const i = parseInt(bits.slice(0, b), 2), rest = bits.slice(b);
  const rank = (rest + "1").indexOf("1") + 1;   // the 1 at the end stands for the case that there is none
  return regs.map((old, r) => (r === i ? Math.max(old, rank) : old));
}

function merge(x: number[], y: number[]): number[] {
  return x.map((rank, i) => Math.max(rank, y[i]));
}

function estimate(regs: number[], alpha: number): number {
  const m = regs.length, empty = regs.filter(r => r === 0).length;
  let e = alpha * m * m / regs.reduce((sum, r) => sum + 2 ** -r, 0);
  if (e <= 2.5 * m && empty > 0) e = m * Math.log(m / empty);
  return Math.round(e * 10) / 10;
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
  await bbCheck("add([0, 0, 0, 0], \"10001\", 2)", "[0,0,3,0]", () => add([0, 0, 0, 0], "10001", 2));
  await bbCheck("add([0, 0, 5, 0], \"10001\", 2)", "[0,0,5,0]", () => add([0, 0, 5, 0], "10001", 2));
  await bbCheck("add([0, 0], \"0000\", 1)", "[4,0]", () => add([0, 0], "0000", 1));
  await bbCheck("merge([1, 4, 0], [2, 3, 0])", "[2,4,0]", () => merge([1, 4, 0], [2, 3, 0]));
  await bbCheck("estimate([1, 0, 0, 2], 0.7)", "2.8", () => estimate([1, 0, 0, 2], 0.7));
  await bbCheck("estimate([3, 2, 4, 2], 0.5)", "11.6", () => estimate([3, 2, 4, 2], 0.5));
  await bbCheck("estimate([4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673)", "113", () => estimate([4, 6, 10, 2, 8, 3, 4, 3, 5, 5, 8, 2, 3, 2, 4, 3], 0.673));
}
bbMain();
