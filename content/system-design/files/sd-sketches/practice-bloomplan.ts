// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Assignment: Size a Bloom filter. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-bloomplan.ts (Node.js 22.18 or newer).

function plan(keys: number, error: number): [number, number] {
  // your code here
  return [0, 0];
}

function alarms(m: number, k: number, keys: number): number {
  // your code here
  return 0;
}

function tooFull(m: number, k: number, keys: number, limit: number): number {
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
  await bbCheck("plan(1000, 0.01)", "[9586,7]", () => plan(1000, 0.01));
  await bbCheck("plan(1000, 0.9)[1]", "1", () => plan(1000, 0.9)[1]);
  await bbCheck("alarms(10000, 7, 1000)", "0.0082", () => alarms(10000, 7, 1000));
  await bbCheck("alarms(16, 2, 3)", "0.0978", () => alarms(16, 2, 3));
  await bbCheck("tooFull(9586, 7, 1000, 0.1)", "2000", () => tooFull(9586, 7, 1000, 0.1));
  await bbCheck("tooFull(9586, 7, 1000, 0.5)", "4000", () => tooFull(9586, 7, 1000, 0.5));
}
bbMain();
