// 8.16 Mock interviews and the final exam
// Assignment: The first bad version. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-firstbad.ts (Node.js 22.18 or newer).

function firstBad(n: number, isBad: (version: number) => boolean): [version: number, calls: number] {
  let low = 1, high = n + 1, calls = 0;
  while (low < high) {
    const middle = Math.floor((low + high) / 2);
    calls++;
    if (isBad(middle)) high = middle;
    else low = middle + 1;
  }
  return [low <= n ? low : 0, calls];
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
  await bbCheck("firstBad(8, v => v >= 6)", "[6,3]", () => firstBad(8, v => v >= 6));
  await bbCheck("firstBad(1000, v => v >= 731)", "[731,10]", () => firstBad(1000, v => v >= 731));
  await bbCheck("firstBad(8, () => false)", "[0,3]", () => firstBad(8, () => false));
  await bbCheck("firstBad(8, () => true)", "[1,4]", () => firstBad(8, () => true));
  await bbCheck("firstBad(1, () => true)", "[1,1]", () => firstBad(1, () => true));
}
bbMain();
