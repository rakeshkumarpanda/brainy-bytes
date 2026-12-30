// 2.2 Caching patterns and failures
// Assignment: A copy with two limits. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-softttl.js (Node.js 22 or newer).

function decide(age, soft, hard, lockFree, dbOk) {
  if (age !== null && age < soft) return "fresh";
  if (age !== null && age < hard) return lockFree && dbOk ? "old and renew" : "old";
  if (!dbOk) return "error";
  return lockFree ? "build" : "wait";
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
  await bbCheck("decide(10, 60, 600, true, true)", "\"fresh\"", () => decide(10, 60, 600, true, true));
  await bbCheck("decide(90, 60, 600, true, true)", "\"old and renew\"", () => decide(90, 60, 600, true, true));
  await bbCheck("decide(90, 60, 600, true, false)", "\"old\"", () => decide(90, 60, 600, true, false));
  await bbCheck("decide(null, 60, 600, false, true)", "\"wait\"", () => decide(null, 60, 600, false, true));
  await bbCheck("decide(700, 60, 600, true, false)", "\"error\"", () => decide(700, 60, 600, true, false));
  await bbCheck("decide(600, 60, 600, true, true)", "\"build\"", () => decide(600, 60, 600, true, true));
}
bbMain();
