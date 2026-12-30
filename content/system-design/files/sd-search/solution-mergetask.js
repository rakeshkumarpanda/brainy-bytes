// 2.7 Search and typeahead
// Assignment: Merge the hits of the shards, with a bookmark. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-mergetask.js (Node.js 22 or newer).

// negative: a stands before b, positive: a stands behind b
const order = (a, b) => b[0] - a[0] || a[1] - b[1];

function nextPage(shards, size, after = null) {
  const sent = shards.flatMap((hits) => {
    const later = hits.filter((hit) => after === null || order(hit, after) > 0);
    return later.slice(0, size);
  });
  return sent.sort(order).slice(0, size);
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
