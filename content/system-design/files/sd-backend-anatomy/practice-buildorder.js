// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-buildorder.js (Node.js 22 or newer).

function buildOrder(needs) {
  // your code here
  return ["?"];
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
  await bbCheck("buildOrder({ service: [\"repo\", \"clock\"], repo: [\"pool\"], pool: [\"config\"] })", "[\"clock\",\"config\",\"pool\",\"repo\",\"service\"]", () => buildOrder({ service: ["repo", "clock"], repo: ["pool"], pool: ["config"] }));
  await bbCheck("buildOrder({ orders: [\"invoices\"], invoices: [\"orders\"] })", "null", () => buildOrder({ orders: ["invoices"], invoices: ["orders"] }));
  await bbCheck("buildOrder({ web: [\"orders\"], admin: [\"orders\"], orders: [] })", "[\"orders\",\"admin\",\"web\"]", () => buildOrder({ web: ["orders"], admin: ["orders"], orders: [] }));
  await bbCheck("buildOrder({})", "[]", () => buildOrder({}));
}
bbMain();
