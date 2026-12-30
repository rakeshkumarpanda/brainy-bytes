// 1.4 Requirements, availability and scalability
// Assignment: What is left of the error budget. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-budgetfn.ts (Node.js 22.18 or newer).

type Day = [total: number, bad: number];

function budgetLeft(slo: number, days: Day[]): number {
  const total = days.reduce((sum, [requests]) => sum + requests, 0);
  const bad = days.reduce((sum, [, failed]) => sum + failed, 0);
  if (total === 0) return 1;
  const budget = (1 - slo) * total;
  return Number(((budget - bad) / budget).toFixed(3));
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
  await bbCheck("budgetLeft(0.999, [[1000000, 300], [1000000, 200]])", "0.75", () => budgetLeft(0.999, [[1000000, 300], [1000000, 200]]));
  await bbCheck("budgetLeft(0.999, [[1000, 3]])", "-2", () => budgetLeft(0.999, [[1000, 3]]));
  await bbCheck("budgetLeft(0.99, [[500, 0], [500, 5]])", "0.5", () => budgetLeft(0.99, [[500, 0], [500, 5]]));
  await bbCheck("budgetLeft(0.999, [])", "1", () => budgetLeft(0.999, []));
}
bbMain();
