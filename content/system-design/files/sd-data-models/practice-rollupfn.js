// 3.2 Choosing a data model
// Assignment: A rollup that can be summed again. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-rollupfn.js (Node.js 22 or newer).

function rollup(points, seconds) {
  // your code here
  return new Map();
}

function average(windows) {
  // your code here
  return -1;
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
  await bbCheck("rollup([[0, 10], [30, 20], [75, 60]], 60)", "{\"0\":[2,10,20,30],\"60\":[1,60,60,60]}", () => rollup([[0, 10], [30, 20], [75, 60]], 60));
  await bbCheck("average(rollup([[0, 10], [30, 20], [75, 60]], 60))", "30", () => average(rollup([[0, 10], [30, 20], [75, 60]], 60)));
  await bbCheck("average(rollup([[5, 1], [6, 2], [7, 3], [100, 10]], 10))", "4", () => average(rollup([[5, 1], [6, 2], [7, 3], [100, 10]], 10)));
  await bbCheck("average(new Map())", "null", () => average(new Map()));
}
bbMain();
