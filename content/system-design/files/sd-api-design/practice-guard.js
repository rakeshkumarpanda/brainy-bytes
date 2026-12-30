// 6.1 API design: REST, GraphQL, gRPC and webhooks
// Assignment: Can this change go live?. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-guard.js (Node.js 22 or newer).

function breaks(before, after) {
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
  await bbCheck("breaks({ request: { a: true }, answer: { x: \"int\" } }, { request: { a: true }, answer: { x: \"int\", y: \"int\" } })", "[]", () => breaks({ request: { a: true }, answer: { x: "int" } }, { request: { a: true }, answer: { x: "int", y: "int" } }));
  await bbCheck("breaks({ request: { a: true }, answer: { x: \"int\" } }, { request: { a: true, b: true, c: false }, answer: { x: \"text\" } })", "[\"b\",\"x\"]", () => breaks({ request: { a: true }, answer: { x: "int" } }, { request: { a: true, b: true, c: false }, answer: { x: "text" } }));
  await bbCheck("breaks({ request: { a: false }, answer: { x: \"int\", z: \"int\" } }, { request: { a: true }, answer: { x: \"int\" } })", "[\"a\",\"z\"]", () => breaks({ request: { a: false }, answer: { x: "int", z: "int" } }, { request: { a: true }, answer: { x: "int" } }));
  await bbCheck("breaks({ request: { a: true }, answer: {} }, { request: {}, answer: {} })", "[]", () => breaks({ request: { a: true }, answer: {} }, { request: {}, answer: {} }));
  await bbCheck("breaks({ request: {}, answer: { n: \"int\" } }, { request: { n: true }, answer: {} })", "[\"n\"]", () => breaks({ request: {}, answer: { n: "int" } }, { request: { n: true }, answer: {} }));
}
bbMain();
