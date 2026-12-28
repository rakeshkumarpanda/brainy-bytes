// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-mergetask.ts (Node.js 22.18 or newer).

type Hit = [score: number, page: number];

function nextPage(shards: Hit[][], size: number, after: Hit | null = null): Hit[] {
  // your code here
  return [[0, 0]];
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
  await bbCheck("nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2)", "[[9,1],[8,2]]", () => nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2));
  await bbCheck("nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2, [8, 2])", "[[7,3],[5,4]]", () => nextPage([[[9, 1], [5, 4]], [[8, 2], [7, 3]]], 2, [8, 2]));
  await bbCheck("nextPage([[[5, 1], [5, 3]], [[5, 2], [4, 9]]], 2, [5, 1])", "[[5,2],[5,3]]", () => nextPage([[[5, 1], [5, 3]], [[5, 2], [4, 9]]], 2, [5, 1]));
  await bbCheck("nextPage([[], [[1, 7]]], 5)", "[[1,7]]", () => nextPage([[], [[1, 7]]], 5));
  await bbCheck("nextPage([[[3, 1]]], 2, [3, 1])", "[]", () => nextPage([[[3, 1]]], 2, [3, 1]));
}
bbMain();
