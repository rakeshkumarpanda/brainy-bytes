// 2.1 Load balancers, proxies and gateways
// Assignment: Two choices that also see errors. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-twochoice.ts (Node.js 22.18 or newer).

function pick(a: number, b: number, openNow: number[], errors: number[], penalty: number): number {
  // your code here
  return b;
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
  await bbCheck("pick(0, 1, [3, 5], [0, 0], 10)", "0", () => pick(0, 1, [3, 5], [0, 0], 10));
  await bbCheck("pick(0, 1, [0, 5], [2, 0], 10)", "1", () => pick(0, 1, [0, 5], [2, 0], 10));
  await bbCheck("pick(1, 0, [4, 4], [0, 0], 10)", "1", () => pick(1, 0, [4, 4], [0, 0], 10));
  await bbCheck("pick(2, 0, [1, 9, 0], [0, 0, 1], 0)", "2", () => pick(2, 0, [1, 9, 0], [0, 0, 1], 0));
}
bbMain();
