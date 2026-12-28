// 7.3 Changing code and settings safely
// Assignment: Judge the canary. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-judge.js (Node.js 22 or newer).

function judge(canary, control, enough) {
  // your code here
  return null;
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
  await bbCheck("judge([100, 9], [2000, 10], 500)", "\"wait\"", () => judge([100, 9], [2000, 10], 500));
  await bbCheck("judge([1800, 20], [34200, 171], 500)", "\"back\"", () => judge([1800, 20], [34200, 171], 500));
  await bbCheck("judge([1800, 15], [34200, 171], 500)", "\"go on\"", () => judge([1800, 15], [34200, 171], 500));
  await bbCheck("judge([1000, 2], [20000, 0], 500)", "\"go on\"", () => judge([1000, 2], [20000, 0], 500));
  await bbCheck("judge([1000, 3], [20000, 0], 500)", "\"back\"", () => judge([1000, 3], [20000, 0], 500));
}
bbMain();
