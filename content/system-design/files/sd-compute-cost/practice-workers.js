// 7.7 Compute, autoscaling and cost
// Assignment: How many workers does the queue need. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-workers.js (Node.js 22 or newer).

function workers(waiting, jobSeconds, maxWait, now, lowest, highest) {
  // your code here
  return now;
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
  await bbCheck("workers(1500, 0.1, 10, 10, 2, 50)", "15", () => workers(1500, 0.1, 10, 10, 2, 50));
  await bbCheck("workers(0, 0.1, 10, 10, 2, 50)", "9", () => workers(0, 0.1, 10, 10, 2, 50));
  await bbCheck("workers(90000, 0.1, 10, 10, 2, 50)", "50", () => workers(90000, 0.1, 10, 10, 2, 50));
  await bbCheck("workers(0, 0.1, 10, 2, 2, 50)", "2", () => workers(0, 0.1, 10, 2, 2, 50));
  await bbCheck("workers(101, 1, 10, 3, 2, 50)", "11", () => workers(101, 1, 10, 3, 2, 50));
}
bbMain();
