// 2.5 Queues and async work
// Assignment: Play a queue with a visibility timeout. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-visible.ts (Node.js 22.18 or newer).

function deliveries(job: number, timeout: number, crashes: (number | null)[]): number {
  // your code here. null in crashes means that this worker never crashes
  return 0;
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
  await bbCheck("deliveries(4, 6, [])", "1", () => deliveries(4, 6, []));
  await bbCheck("deliveries(4, 6, [2])", "2", () => deliveries(4, 6, [2]));
  await bbCheck("deliveries(9, 6, [])", "2", () => deliveries(9, 6, []));
  await bbCheck("deliveries(6, 6, [null])", "1", () => deliveries(6, 6, [null]));
  await bbCheck("deliveries(4, 6, [1, 3, 0])", "4", () => deliveries(4, 6, [1, 3, 0]));
  await bbCheck("deliveries(13, 6, [])", "3", () => deliveries(13, 6, []));
}
bbMain();
