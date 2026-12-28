// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-learning.ts (Node.js 22.18 or newer).

function average(values: number[]): number {
  return values.reduce((a, b) => a + b, 0) / values.length;
}

function suspectAfter(gaps: number[], k: number, floor: number): number {
  const mean = average(gaps);
  const spread = Math.sqrt(average(gaps.map(g => (g - mean) ** 2)));
  return Math.round(mean + k * Math.max(spread, floor));
}

function alarms(arrivals: number[], k: number, floor: number, window: number): number[] {
  const gaps: number[] = [], found: number[] = [];
  for (let i = 1; i < arrivals.length; i++) {
    const gap = arrivals[i] - arrivals[i - 1];
    if (gaps.length >= 3 && gap > suspectAfter(gaps.slice(-window), k, floor)) found.push(arrivals[i]);
    gaps.push(gap);
  }
  return found;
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
  await bbCheck("suspectAfter([1000, 1000, 1000], 4, 50)", "1200", () => suspectAfter([1000, 1000, 1000], 4, 50));
  await bbCheck("suspectAfter([900, 1100, 900, 1100], 3, 50)", "1300", () => suspectAfter([900, 1100, 900, 1100], 3, 50));
  await bbCheck("suspectAfter([500], 2, 0)", "500", () => suspectAfter([500], 2, 0));
  await bbCheck("alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10)", "[600]", () => alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10));
  await bbCheck("alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3)", "[600]", () => alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3));
  await bbCheck("alarms([0, 100, 500], 1, 1, 5)", "[]", () => alarms([0, 100, 500], 1, 1, 5));
}
bbMain();
