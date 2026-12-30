// 8.16 Mock interviews and the final exam
// Assignment: Close the month. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-month.js (Node.js 22 or newer).

function bills(reports, wait) {
  const seen = new Set();
  const sums = new Map();       // customer -> month -> calls
  for (const [id, customer, used, calls, late] of reports) {
    if (seen.has(id)) continue;
    seen.add(id);
    const month = late <= wait ? used : used + 1;
    const bill = sums.get(customer) ?? new Map();
    bill.set(month, (bill.get(month) ?? 0) + calls);
    sums.set(customer, bill);
  }
  const rows = [...sums].flatMap(([customer, bill]) =>
    [...bill].map(([month, calls]) => [customer, month, calls]));
  return rows.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]));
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
