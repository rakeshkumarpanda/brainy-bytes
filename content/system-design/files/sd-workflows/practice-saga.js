// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: A saga that reports every call. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-saga.js (Node.js 22 or newer).

// tries is null when the step has no undo

function saga(steps) {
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
  await bbCheck("saga([[\"flight\", true, 1], [\"hotel\", true, 1]])", "[\"do flight\",\"do hotel\"]", () => saga([["flight", true, 1], ["hotel", true, 1]]));
  await bbCheck("saga([[\"flight\", true, 1], [\"hotel\", true, 2], [\"car\", false, 1]])", "[\"do flight\",\"do hotel\",\"do car\",\"undo hotel\",\"undo hotel\",\"undo flight\"]", () => saga([["flight", true, 1], ["hotel", true, 2], ["car", false, 1]]));
  await bbCheck("saga([[\"mail\", true, null], [\"car\", false, 1]])", "[\"do mail\",\"do car\",\"person mail\"]", () => saga([["mail", true, null], ["car", false, 1]]));
  await bbCheck("saga([[\"flight\", false, 3], [\"hotel\", true, 1]])", "[\"do flight\"]", () => saga([["flight", false, 3], ["hotel", true, 1]]));
  await bbCheck("saga([])", "[]", () => saga([]));
  await bbCheck("saga([[\"a\", true, 1], [\"b\", true, null], [\"c\", true, 1], [\"d\", false, null]])", "[\"do a\",\"do b\",\"do c\",\"do d\",\"undo c\",\"person b\",\"undo a\"]", () => saga([["a", true, 1], ["b", true, null], ["c", true, 1], ["d", false, null]]));
}
bbMain();
