// 7.3 Changing code and settings safely
// Assignment: Judge the canary. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-judge.ts (Node.js 22.18 or newer).

type Counts = [requests: number, errors: number];

function judge(canary: Counts, control: Counts, enough: number): "wait" | "back" | "go on" {
  const [seen, errors] = canary;
  if (seen < enough) return "wait";
  const expected = seen * control[1] / control[0];
  const tooMany = errors > expected + 3 * Math.sqrt(expected) && errors > expected + 2;
  return tooMany ? "back" : "go on";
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
  await bbCheck("judge([100, 9], [2000, 10], 500)", "\"wait\"", () => judge([100, 9], [2000, 10], 500));
  await bbCheck("judge([1800, 20], [34200, 171], 500)", "\"back\"", () => judge([1800, 20], [34200, 171], 500));
  await bbCheck("judge([1800, 15], [34200, 171], 500)", "\"go on\"", () => judge([1800, 15], [34200, 171], 500));
  await bbCheck("judge([1000, 2], [20000, 0], 500)", "\"go on\"", () => judge([1000, 2], [20000, 0], 500));
  await bbCheck("judge([1000, 3], [20000, 0], 500)", "\"back\"", () => judge([1000, 3], [20000, 0], 500));
}
bbMain();
