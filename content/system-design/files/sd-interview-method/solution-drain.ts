// 1.5 The design interview method
// Assignment: How long until the queue is empty. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-drain.ts (Node.js 22.18 or newer).

function drain(burstRate: number, burstSeconds: number, normalRate: number, workerRate: number): number | null {
  const backlog = Math.max(0, (burstRate - workerRate) * burstSeconds);
  if (backlog === 0) return 0;
  const spare = workerRate - normalRate;                 // what is left to empty the queue
  if (spare <= 0) return null;
  return Math.round(10 * backlog / spare) / 10;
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
  await bbCheck("drain(20000, 60, 4000, 6000)", "420", () => drain(20000, 60, 4000, 6000));
  await bbCheck("drain(20000, 60, 4000, 4000)", "null", () => drain(20000, 60, 4000, 4000));
  await bbCheck("drain(3000, 60, 1000, 5000)", "0", () => drain(3000, 60, 1000, 5000));
  await bbCheck("drain(20000, 60, 4000, 10000)", "100", () => drain(20000, 60, 4000, 10000));
}
bbMain();
