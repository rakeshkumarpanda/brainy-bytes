// 7.2 SLOs, incidents and postmortems
// Assignment: Does it ring?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-ring.js (Node.js 22 or newer).

function rings(errors, slo, long, short, limit) {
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
  await bbCheck("rings([...Array(50).fill(0), ...Array(10).fill(1)], 0.999, 60, 5, 14.4)", "true", () => rings([...Array(50).fill(0), ...Array(10).fill(1)], 0.999, 60, 5, 14.4));
  await bbCheck("rings([...Array(10).fill(1), ...Array(5).fill(0)], 0.999, 60, 5, 14.4)", "false", () => rings([...Array(10).fill(1), ...Array(5).fill(0)], 0.999, 60, 5, 14.4));
  await bbCheck("rings(Array(30).fill(0.02), 0.999, 60, 5, 14.4)", "false", () => rings(Array(30).fill(0.02), 0.999, 60, 5, 14.4));
  await bbCheck("rings(Array(44).fill(0.02), 0.999, 60, 5, 14.4)", "true", () => rings(Array(44).fill(0.02), 0.999, 60, 5, 14.4));
  await bbCheck("rings(Array(60).fill(0.02), 0.99, 60, 5, 14.4)", "false", () => rings(Array(60).fill(0.02), 0.99, 60, 5, 14.4));
}
bbMain();
