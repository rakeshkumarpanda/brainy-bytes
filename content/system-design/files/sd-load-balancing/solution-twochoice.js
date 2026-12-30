// 2.1 Load balancers, proxies and gateways
// Assignment: Two choices that also see errors. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-twochoice.js (Node.js 22 or newer).

function pick(a, b, openNow, errors, penalty) {
  const score = (s) => openNow[s] + errors[s] * penalty;
  return score(a) <= score(b) ? a : b;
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
  await bbCheck("pick(0, 1, [3, 5], [0, 0], 10)", "0", () => pick(0, 1, [3, 5], [0, 0], 10));
  await bbCheck("pick(0, 1, [0, 5], [2, 0], 10)", "1", () => pick(0, 1, [0, 5], [2, 0], 10));
  await bbCheck("pick(1, 0, [4, 4], [0, 0], 10)", "1", () => pick(1, 0, [4, 4], [0, 0], 10));
  await bbCheck("pick(2, 0, [1, 9, 0], [0, 0, 1], 0)", "2", () => pick(2, 0, [1, 9, 0], [0, 0, 1], 0));
}
bbMain();
