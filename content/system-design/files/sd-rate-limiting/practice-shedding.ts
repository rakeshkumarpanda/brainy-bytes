// 2.6 Rate limiting and load shedding
// Assignment: Refuse the least important first. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-shedding.ts (Node.js 22.18 or newer).

type Request = [level: number, cost: number];      // level is the class of the task

function shed(requests: Request[], capacity: number): number[] {
  // your code here. The method sort keeps the order of equal elements, and it needs a function to compare numbers
  return [-1];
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
  await bbCheck("shed([[1, 1], [0, 1], [2, 1], [0, 1]], 3)", "[0,1,3]", () => shed([[1, 1], [0, 1], [2, 1], [0, 1]], 3));
  await bbCheck("shed([[2, 5], [1, 5], [0, 5]], 10)", "[1,2]", () => shed([[2, 5], [1, 5], [0, 5]], 10));
  await bbCheck("shed([[0, 8], [0, 5], [1, 2]], 10)", "[0,2]", () => shed([[0, 8], [0, 5], [1, 2]], 10));
  await bbCheck("shed([[0, 1]], 0)", "[]", () => shed([[0, 1]], 0));
  await bbCheck("shed([], 5)", "[]", () => shed([], 5));
}
bbMain();
