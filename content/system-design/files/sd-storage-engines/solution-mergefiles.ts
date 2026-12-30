// 3.3 Logs, LSM trees and B-trees
// Assignment: Merge sorted files. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-mergefiles.ts (Node.js 22.18 or newer).

type Entry = [key: number, value: string | null];

function mergeFiles(files: Entry[][], last: boolean): Entry[] {
  const newest = new Map<number, string | null>();
  for (const file of files.toReversed()) {
    for (const [key, value] of file) newest.set(key, value);
  }
  return [...newest].filter(([, value]) => !last || value !== null).sort(([a], [b]) => a - b);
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
  await bbCheck("mergeFiles([[[1, \"new\"], [3, \"c\"]], [[1, \"old\"], [2, \"b\"]]], true)", "[[1,\"new\"],[2,\"b\"],[3,\"c\"]]", () => mergeFiles([[[1, "new"], [3, "c"]], [[1, "old"], [2, "b"]]], true));
  await bbCheck("mergeFiles([[[2, null]], [[1, \"a\"], [2, \"b\"]]], true)", "[[1,\"a\"]]", () => mergeFiles([[[2, null]], [[1, "a"], [2, "b"]]], true));
  await bbCheck("mergeFiles([[[2, null]], [[1, \"a\"], [2, \"b\"]]], false)", "[[1,\"a\"],[2,null]]", () => mergeFiles([[[2, null]], [[1, "a"], [2, "b"]]], false));
  await bbCheck("mergeFiles([[[5, \"z\"]], [[5, null]], [[5, \"y\"]]], true)", "[[5,\"z\"]]", () => mergeFiles([[[5, "z"]], [[5, null]], [[5, "y"]]], true));
  await bbCheck("mergeFiles([], true)", "[]", () => mergeFiles([], true));
}
bbMain();
