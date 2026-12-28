// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-month.js (Node.js 22 or newer).

function bills(reports, wait) {
  // your code here
  return [["?", 0, 0]];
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
  await bbCheck("bills([[\"a\", \"Kaya\", 3, 500, 0], [\"a\", \"Kaya\", 3, 500, 1], [\"b\", \"Kaya\", 3, 200, 9]], 3)", "[[\"Kaya\",3,500],[\"Kaya\",4,200]]", () => bills([["a", "Kaya", 3, 500, 0], ["a", "Kaya", 3, 500, 1], ["b", "Kaya", 3, 200, 9]], 3));
  await bbCheck("bills([[\"a\", \"Kaya\", 3, 500, 2], [\"b\", \"Ortiz\", 3, 100, 0], [\"c\", \"Kaya\", 4, 50, 0]], 3)", "[[\"Kaya\",3,500],[\"Kaya\",4,50],[\"Ortiz\",3,100]]", () => bills([["a", "Kaya", 3, 500, 2], ["b", "Ortiz", 3, 100, 0], ["c", "Kaya", 4, 50, 0]], 3));
  await bbCheck("bills([[\"a\", \"Kaya\", 3, 500, 5], [\"b\", \"Kaya\", 4, 70, 0]], 0)", "[[\"Kaya\",4,570]]", () => bills([["a", "Kaya", 3, 500, 5], ["b", "Kaya", 4, 70, 0]], 0));
  await bbCheck("bills([], 3)", "[]", () => bills([], 3));
}
bbMain();
