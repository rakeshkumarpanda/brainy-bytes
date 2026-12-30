// 1.1 What happens when you open a link
// Assignment: Add up the time of one request. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-reqtime.ts (Node.js 22.18 or newer).

function requestTime(rtt: number, dnsCached: boolean, reuse: boolean, cacheHit: boolean): number {
  // your code here
  return 0;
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
  await bbCheck("requestTime(40, false, false, false)", "197", () => requestTime(40, false, false, false));
  await bbCheck("requestTime(40, true, true, true)", "47", () => requestTime(40, true, true, true));
  await bbCheck("requestTime(100, true, false, true)", "307", () => requestTime(100, true, false, true));
  await bbCheck("requestTime(10, false, true, false)", "57", () => requestTime(10, false, true, false));
}
bbMain();
