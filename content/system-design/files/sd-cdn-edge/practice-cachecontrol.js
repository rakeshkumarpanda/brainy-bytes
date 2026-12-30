// 2.3 CDNs and the edge
// Assignment: Read the label like an edge server. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-cachecontrol.js (Node.js 22 or newer).

function edgeTtl(header) {
  // your code here
  return -1;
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
  await bbCheck("edgeTtl(\"public, max-age=10, s-maxage=60\")", "60", () => edgeTtl("public, max-age=10, s-maxage=60"));
  await bbCheck("edgeTtl(\"Max-Age=300\")", "300", () => edgeTtl("Max-Age=300"));
  await bbCheck("edgeTtl(\"private, max-age=600\")", "0", () => edgeTtl("private, max-age=600"));
  await bbCheck("edgeTtl(\"max-age=60, no-cache\")", "0", () => edgeTtl("max-age=60, no-cache"));
  await bbCheck("edgeTtl(\"\")", "0", () => edgeTtl(""));
}
bbMain();
