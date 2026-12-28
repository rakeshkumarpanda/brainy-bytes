// 8.8 Design video streaming and file sync
// Assignment: The decision of a sync program. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-decide.js (Node.js 22 or newer).

                 // path -> content

function decide(laptop, base, server) {
  // your code here. A path that is not there gives undefined
  return {};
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
  await bbCheck("decide({ a: \"1\" }, { a: \"1\" }, {})", "{\"a\":\"delete on laptop\"}", () => decide({ a: "1" }, { a: "1" }, {}));
  await bbCheck("decide({ a: \"1\" }, {}, {})", "{\"a\":\"up\"}", () => decide({ a: "1" }, {}, {}));
  await bbCheck("decide({ a: \"2\", b: \"x\" }, { a: \"1\", b: \"x\" }, { a: \"3\", b: \"y\" })", "{\"a\":\"conflict\",\"b\":\"down\"}", () => decide({ a: "2", b: "x" }, { a: "1", b: "x" }, { a: "3", b: "y" }));
  await bbCheck("decide({}, { a: \"1\", c: \"1\" }, { a: \"2\", c: \"1\" })", "{\"a\":\"down\",\"c\":\"delete on server\"}", () => decide({}, { a: "1", c: "1" }, { a: "2", c: "1" }));
}
bbMain();
