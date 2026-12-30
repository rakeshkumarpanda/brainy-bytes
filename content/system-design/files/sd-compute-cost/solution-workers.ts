// 7.7 Compute, autoscaling and cost
// Assignment: How many workers does the queue need. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-workers.ts (Node.js 22.18 or newer).

function workers(waiting: number, jobSeconds: number, maxWait: number, now: number, lowest: number, highest: number): number {
  let wanted = Math.ceil(waiting * jobSeconds / maxWait);
  if (wanted < now) wanted = now - 1;
  return Math.max(lowest, Math.min(highest, wanted));
}

function bbShow(v: unknown): string {
  const plain = (k: string, x: unknown) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call: string, want: string, test: () => unknown) {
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
