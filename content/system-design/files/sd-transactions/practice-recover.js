// 4.5 Isolation anomalies and distributed transactions
// Assignment: After the crash. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-recover.js (Node.js 22 or newer).

function decide(states, log) {
  // your code here
  return "wait";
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
  await bbCheck("decide([\"yes\", \"yes\"], \"commit\")", "\"commit\"", () => decide(["yes", "yes"], "commit"));
  await bbCheck("decide([\"yes\", \"yes\"], \"\")", "\"abort\"", () => decide(["yes", "yes"], ""));
  await bbCheck("decide([\"yes\", \"yes\"], null)", "\"wait\"", () => decide(["yes", "yes"], null));
  await bbCheck("decide([\"yes\", \"committed\"], null)", "\"commit\"", () => decide(["yes", "committed"], null));
  await bbCheck("decide([\"yes\", \"working\"], null)", "\"abort\"", () => decide(["yes", "working"], null));
  await bbCheck("decide([\"yes\", \"aborted\"], null)", "\"abort\"", () => decide(["yes", "aborted"], null));
  await bbCheck("decide([\"committed\", \"aborted\"], null)", "\"broken\"", () => decide(["committed", "aborted"], null));
  await bbCheck("decide([\"committed\", \"yes\"], \"\")", "\"broken\"", () => decide(["committed", "yes"], ""));
  await bbCheck("decide([\"working\", \"yes\"], \"commit\")", "\"broken\"", () => decide(["working", "yes"], "commit"));
}
bbMain();
