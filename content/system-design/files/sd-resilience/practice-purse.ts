// 6.7 Resilience: when the neighbours are in trouble
// Assignment: A purse for retries. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-purse.ts (Node.js 22.18 or newer).

function retries(results: string, most: number, ratio: number): number {
  // your code here
  return -1;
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
  await bbCheck("retries(\"ssfss\", 10, 0.1)", "1", () => retries("ssfss", 10, 0.1));
  await bbCheck("retries(\"ffffffff\", 10, 0.1)", "4", () => retries("ffffffff", 10, 0.1));
  await bbCheck("retries(\"sfsfsfsf\", 4, 1)", "4", () => retries("sfsfsfsf", 4, 1));
  await bbCheck("retries(\"ffss\".repeat(3), 4, 0.5)", "1", () => retries("ffss".repeat(3), 4, 0.5));
  await bbCheck("retries(\"\", 10, 0.1)", "0", () => retries("", 10, 0.1));
}
bbMain();
