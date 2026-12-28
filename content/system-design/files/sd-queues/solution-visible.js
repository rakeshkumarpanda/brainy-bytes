// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-visible.js (Node.js 22 or newer).

function deliveries(job, timeout, crashes) {
  let firstAck = Infinity;
  let count = 0;
  while (count * timeout < firstAck) {
    const start = count * timeout;
    const crash = crashes[count] ?? Infinity;      // never, also after the end of the list
    count += 1;
    if (crash >= job) firstAck = Math.min(firstAck, start + job);
  }
  return count;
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
  await bbCheck("deliveries(4, 6, [])", "1", () => deliveries(4, 6, []));
  await bbCheck("deliveries(4, 6, [2])", "2", () => deliveries(4, 6, [2]));
  await bbCheck("deliveries(9, 6, [])", "2", () => deliveries(9, 6, []));
  await bbCheck("deliveries(6, 6, [null])", "1", () => deliveries(6, 6, [null]));
  await bbCheck("deliveries(4, 6, [1, 3, 0])", "4", () => deliveries(4, 6, [1, 3, 0]));
  await bbCheck("deliveries(13, 6, [])", "3", () => deliveries(13, 6, []));
}
bbMain();
