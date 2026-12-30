// 6.9 Testing distributed systems
// Assignment: Make the finding small. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-shrink.ts (Node.js 22.18 or newer).

function shrink(numbers: number[], fails: (list: number[]) => boolean): number[] {
  let now = numbers;
  let i = 0;
  while (i < now.length) {
    const shorter = [...now.slice(0, i), ...now.slice(i + 1)];
    if (fails(shorter)) now = shorter;
    else i++;
  }
  return now;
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
  await bbCheck("shrink([17, 4, 23, 9, 4, 12], (l) => l.length !== new Set(l).size)", "[4,4]", () => shrink([17, 4, 23, 9, 4, 12], (l) => l.length !== new Set(l).size));
  await bbCheck("shrink([1, 30, 2, 40], (l) => l.some((x) => x > 20))", "[40]", () => shrink([1, 30, 2, 40], (l) => l.some((x) => x > 20)));
  await bbCheck("shrink([5, 6], (l) => l.reduce((a, b) => a + b, 0) === 11)", "[5,6]", () => shrink([5, 6], (l) => l.reduce((a, b) => a + b, 0) === 11));
  await bbCheck("shrink([1, 2, 3], () => true)", "[]", () => shrink([1, 2, 3], () => true));
}
bbMain();
