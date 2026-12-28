// 7.6 Containers and Kubernetes from zero
// Assignment: One step of a rolling update. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-roll.js (Node.js 22 or newer).

function nextStep(wanted, surge, missing, old, newReady, newStarting) {
  // your code here
  return [0, 0];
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
  await bbCheck("nextStep(4, 1, 0, 4, 0, 0)", "[0,1]", () => nextStep(4, 1, 0, 4, 0, 0));
  await bbCheck("nextStep(4, 1, 0, 4, 0, 1)", "[0,0]", () => nextStep(4, 1, 0, 4, 0, 1));
  await bbCheck("nextStep(4, 1, 0, 4, 1, 0)", "[1,1]", () => nextStep(4, 1, 0, 4, 1, 0));
  await bbCheck("nextStep(4, 0, 1, 4, 0, 0)", "[1,1]", () => nextStep(4, 0, 1, 4, 0, 0));
  await bbCheck("nextStep(4, 1, 0, 1, 4, 0)", "[1,0]", () => nextStep(4, 1, 0, 1, 4, 0));
}
bbMain();
