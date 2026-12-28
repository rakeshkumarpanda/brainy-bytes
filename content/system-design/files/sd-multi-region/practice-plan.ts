// 7.5 Several regions and disaster recovery
// Assignment: Choose the way back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-plan.ts (Node.js 22.18 or newer).

function wayBack(backups: number[], gap: number | null, mistake: number): [backup: number, reached: number] | null {
  // your code here
  return [-1, -1];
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
  await bbCheck("wayBack([0, 1440], null, 2000)", "[1440,1999]", () => wayBack([0, 1440], null, 2000));
  await bbCheck("wayBack([0, 1440], 1700, 2000)", "[1440,1700]", () => wayBack([0, 1440], 1700, 2000));
  await bbCheck("wayBack([0, 1440], 900, 2000)", "[1440,1999]", () => wayBack([0, 1440], 900, 2000));
  await bbCheck("wayBack([0, 1440], null, 1440)", "[0,1439]", () => wayBack([0, 1440], null, 1440));
  await bbCheck("wayBack([500], null, 300)", "null", () => wayBack([500], null, 300));
}
bbMain();
