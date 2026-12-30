// 4.2 Time, order and unique ids
// Assignment: An id maker for a clock that goes back. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-maker.ts (Node.js 22.18 or newer).

function makeIds(times: number[], machine: number, patience: number): (number | null)[] {
  // your code here
  return [];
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
  await bbCheck("makeIds([5, 5, 6], 3, 0)", "[5168,5169,6192]", () => makeIds([5, 5, 6], 3, 0));
  await bbCheck("makeIds([10, 8, 10], 0, 5)", "[10240,10241,10242]", () => makeIds([10, 8, 10], 0, 5));
  await bbCheck("makeIds([10, 2, 11], 0, 5)", "[10240,null,11264]", () => makeIds([10, 2, 11], 0, 5));
  await bbCheck("makeIds(Array(18).fill(1), 1, 1).slice(-3)", "[1055,2064,2065]", () => makeIds(Array(18).fill(1), 1, 1).slice(-3));
  await bbCheck("new Set(makeIds(Array(100).fill(1), 1, 99)).size", "100", () => new Set(makeIds(Array(100).fill(1), 1, 99)).size);
}
bbMain();
