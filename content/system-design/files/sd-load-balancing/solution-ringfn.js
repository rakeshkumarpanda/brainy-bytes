// 2.1 Load balancers, proxies and gateways
// Assignment: Find the server on the ring. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-ringfn.js (Node.js 22 or newer).

function owner(ring, position) {
  if (ring.length === 0) return null;
  const sorted = [...ring].sort((a, b) => a[0] - b[0]);            // by number, and the list of the caller stays as it is
  const next = sorted.find(([at]) => at >= position) ?? sorted[0];   // nothing found: over the top of the ring
  return next[1];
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
  await bbCheck("owner([[50, \"A\"], [150, \"B\"], [300, \"C\"]], 60)", "\"B\"", () => owner([[50, "A"], [150, "B"], [300, "C"]], 60));
  await bbCheck("owner([[300, \"C\"], [50, \"A\"], [150, \"B\"]], 150)", "\"B\"", () => owner([[300, "C"], [50, "A"], [150, "B"]], 150));
  await bbCheck("owner([[50, \"A\"], [150, \"B\"], [300, \"C\"]], 310)", "\"A\"", () => owner([[50, "A"], [150, "B"], [300, "C"]], 310));
  await bbCheck("owner([], 5)", "null", () => owner([], 5));
}
bbMain();
