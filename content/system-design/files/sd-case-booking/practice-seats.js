// 8.6 Design ticket booking and flash sales
// Assignment: Holds that end by themselves. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-seats.js (Node.js 22 or newer).

function seats(events, length) {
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
  await bbCheck("seats([[0, \"hold\", \"A\"], [5, \"hold\", \"B\"], [8, \"pay\", \"A\"], [20, \"hold\", \"B\"]], 10)", "[true,false,true,false]", () => seats([[0, "hold", "A"], [5, "hold", "B"], [8, "pay", "A"], [20, "hold", "B"]], 10));
  await bbCheck("seats([[0, \"hold\", \"A\"], [10, \"hold\", \"B\"], [12, \"pay\", \"A\"], [13, \"pay\", \"B\"]], 10)", "[true,true,false,true]", () => seats([[0, "hold", "A"], [10, "hold", "B"], [12, "pay", "A"], [13, "pay", "B"]], 10));
  await bbCheck("seats([[0, \"hold\", \"A\"], [12, \"pay\", \"A\"]], 10)", "[true,false]", () => seats([[0, "hold", "A"], [12, "pay", "A"]], 10));
  await bbCheck("seats([], 10)", "[]", () => seats([], 10));
}
bbMain();
