// 6.6 Anatomy of a production service
// Assignment: What to answer to the doctor. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-probes.js (Node.js 22 or newer).

function probe(kind, state) {
  // your code here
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
  await bbCheck("probe(\"live\", { started: true, stuck: false, database: false, leaving: false })", "200", () => probe("live", { started: true, stuck: false, database: false, leaving: false }));
  await bbCheck("probe(\"live\", { started: true, stuck: true, database: true, leaving: false })", "503", () => probe("live", { started: true, stuck: true, database: true, leaving: false }));
  await bbCheck("probe(\"ready\", { started: false, stuck: false, database: true, leaving: false })", "503", () => probe("ready", { started: false, stuck: false, database: true, leaving: false }));
  await bbCheck("probe(\"ready\", { started: true, stuck: false, database: false, leaving: false })", "200", () => probe("ready", { started: true, stuck: false, database: false, leaving: false }));
  await bbCheck("probe(\"ready\", { started: true, stuck: false, database: true, leaving: true })", "503", () => probe("ready", { started: true, stuck: false, database: true, leaving: true }));
}
bbMain();
