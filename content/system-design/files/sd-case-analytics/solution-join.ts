// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Assignment: Join what many servers report. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-join.ts (Node.js 22.18 or newer).

type Part = { count: number; sum: number; max: number; boxes: number[] };

function join(parts: Part[]): [average: number, largest: number, p95: number] {
  const edges = [10, 50, 100, 500, 1000];
  const add = (pick: (part: Part) => number) => parts.reduce((total, part) => total + pick(part), 0);
  const count = add((part) => part.count);
  const average = add((part) => part.sum) / count;
  const p95 = edges.find((_, i) => add((part) => part.boxes[i]) * 100 >= 95 * count)!;
  return [Math.round(average * 10) / 10, Math.max(...parts.map((part) => part.max)), p95];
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
  await bbCheck("join([{ count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }])", "[60,700,500]", () => join([{ count: 900, sum: 36000, max: 90, boxes: [0, 800, 900, 900, 900] }, { count: 100, sum: 24000, max: 700, boxes: [0, 0, 0, 90, 100] }]));
  await bbCheck("join([{ count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }])", "[5,9,10]", () => join([{ count: 10, sum: 50, max: 9, boxes: [10, 10, 10, 10, 10] }]));
  await bbCheck("join([{ count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }])", "[250,400,500]", () => join([{ count: 0, sum: 0, max: 0, boxes: [0, 0, 0, 0, 0] }, { count: 4, sum: 1000, max: 400, boxes: [0, 1, 2, 4, 4] }]));
}
bbMain();
