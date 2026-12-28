// 2.6 Rate limiting and load shedding
// Assignment: Write GCRA with a waiting time. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-gcratask.ts (Node.js 22.18 or newer).

function gcra(times: number[], step: number, size: number): number[] {
  // your code here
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
  await bbCheck("gcra([0, 0, 0, 0, 0, 1000, 2000], 2000, 4)", "[0,0,0,0,2000,1000,0]", () => gcra([0, 0, 0, 0, 0, 1000, 2000], 2000, 4));
  await bbCheck("gcra([0, 100, 200], 200, 1)", "[0,100,0]", () => gcra([0, 100, 200], 200, 1));
  await bbCheck("gcra([0, 0, 0], 200, 2)", "[0,0,200]", () => gcra([0, 0, 0], 200, 2));
  await bbCheck("gcra([], 200, 2)", "[]", () => gcra([], 200, 2));
  await bbCheck("gcra([5000, 5000, 9000], 1000, 1)", "[0,1000,0]", () => gcra([5000, 5000, 9000], 1000, 1));
}
bbMain();
