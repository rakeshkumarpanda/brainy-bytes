// 1.4 Requirements, availability and scalability
// Assignment: Availability of a chain with copies. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-chainfn.js (Node.js 22 or newer).

function chain(parts) {
  // your code here. Number(x.toFixed(6)) leaves 6 decimals
  return 0;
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
  await bbCheck("chain([[0.999, 1], [0.999, 1], [0.999, 1]])", "0.997003", () => chain([[0.999, 1], [0.999, 1], [0.999, 1]]));
  await bbCheck("chain([[0.99, 2]])", "0.9999", () => chain([[0.99, 2]]));
  await bbCheck("chain([[0.999, 2], [0.9, 1]])", "0.899999", () => chain([[0.999, 2], [0.9, 1]]));
  await bbCheck("chain([])", "1", () => chain([]));
}
bbMain();
