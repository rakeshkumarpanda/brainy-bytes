// 1.3 Latency numbers, percentiles and estimation
// Assignment: From users to peak requests. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-peakfn.js (Node.js 22 or newer).

function peakQps(dau, actionsEach, peakFactor) {
  const perDay = dau * actionsEach;
  return Math.round(perDay / 86_400 * peakFactor);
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
  await bbCheck("peakQps(50_000_000, 2, 3)", "3472", () => peakQps(50_000_000, 2, 3));
  await bbCheck("peakQps(86_400, 1, 1)", "1", () => peakQps(86_400, 1, 1));
  await bbCheck("peakQps(1_000_000, 10, 2)", "231", () => peakQps(1_000_000, 10, 2));
  await bbCheck("peakQps(200_000_000, 40, 3)", "277778", () => peakQps(200_000_000, 40, 3));
}
bbMain();
