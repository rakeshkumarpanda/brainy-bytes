// 2.4 Object and blob storage
// Assignment: Plan the parts of an upload. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-planparts.ts (Node.js 22.18 or newer).

type Part = [number: number, start: number, length: number];

function plan(size: number, wanted: number, done: number[]): Part[] {
  const part = Math.max(wanted, 5, Math.ceil(size / 10_000));
  const have = new Set(done);
  const missing: Part[] = [];
  for (let number = 1, start = 0; start < size; number++, start += part) {
    if (!have.has(number)) missing.push([number, start, Math.min(part, size - start)]);
  }
  return missing;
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
  await bbCheck("plan(22, 10, [])", "[[1,0,10],[2,10,10],[3,20,2]]", () => plan(22, 10, []));
  await bbCheck("plan(22, 10, [1, 3])", "[[2,10,10]]", () => plan(22, 10, [1, 3]));
  await bbCheck("plan(12, 1, [])", "[[1,0,5],[2,5,5],[3,10,2]]", () => plan(12, 1, []));
  await bbCheck("plan(200000, 5, Array.from({ length: 9999 }, (_, i) => i + 2))", "[[1,0,20]]", () => plan(200000, 5, Array.from({ length: 9999 }, (_, i) => i + 2)));
  await bbCheck("plan(10, 5, [1, 2])", "[]", () => plan(10, 5, [1, 2]));
}
bbMain();
