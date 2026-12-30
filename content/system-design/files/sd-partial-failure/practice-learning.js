// 4.1 The trouble with distributed systems
// Assignment: A detector that learns. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-learning.js (Node.js 22 or newer).

function suspectAfter(gaps, k, floor) {
  // your code here
  return 0;
}

function alarms(arrivals, k, floor, window) {
  // your code here
  return [];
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
  await bbCheck("suspectAfter([1000, 1000, 1000], 4, 50)", "1200", () => suspectAfter([1000, 1000, 1000], 4, 50));
  await bbCheck("suspectAfter([900, 1100, 900, 1100], 3, 50)", "1300", () => suspectAfter([900, 1100, 900, 1100], 3, 50));
  await bbCheck("suspectAfter([500], 2, 0)", "500", () => suspectAfter([500], 2, 0));
  await bbCheck("alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10)", "[600]", () => alarms([0, 100, 200, 300, 400, 600, 700], 3, 10, 10));
  await bbCheck("alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3)", "[600]", () => alarms([0, 100, 200, 300, 600, 900, 1200], 3, 10, 3));
  await bbCheck("alarms([0, 100, 500], 1, 1, 5)", "[]", () => alarms([0, 100, 500], 1, 1, 5));
}
bbMain();
