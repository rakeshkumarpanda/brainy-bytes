// 7.7 Compute, autoscaling and cost
// Assignment: Find the crossing point. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-cross.ts (Node.js 22.18 or newer).

function crossing(costPerMillion: number, containerMonth: number, atOnce: number, seconds: number, minimum = 2): number | null {
  for (let rate = 1; rate <= 10_000; rate++) {
    const functionCost = rate * 3600 * 730 / 1e6 * costPerMillion;
    const count = Math.max(minimum, Math.ceil(rate * seconds / atOnce));
    if (count * containerMonth < functionCost) return rate;
  }
  return null;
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
  await bbCheck("crossing(1.87, 36.04, 20, 0.1)", "15", () => crossing(1.87, 36.04, 20, 0.1));
  await bbCheck("crossing(16.87, 36.04, 20, 1.0)", "2", () => crossing(16.87, 36.04, 20, 1.0));
  await bbCheck("crossing(1.87, 36.04, 20, 0.1, 6)", "45", () => crossing(1.87, 36.04, 20, 0.1, 6));
  await bbCheck("crossing(0.10, 36.04, 1, 0.1)", "null", () => crossing(0.10, 36.04, 1, 0.1));
}
bbMain();
