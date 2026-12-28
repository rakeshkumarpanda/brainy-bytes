// 1.3 Latency numbers, percentiles and estimation
// Assignment: Nearest rank percentile. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-pctfn.ts (Node.js 22.18 or newer).

function percentile(values: number[], p: number): number {
  const ordered = [...values].sort((a, b) => a - b);
  const rank = Math.max(1, Math.ceil(p * ordered.length / 100));
  return ordered[rank - 1];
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
  await bbCheck("percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)", "13", () => percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50));
  await bbCheck("percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)", "480", () => percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95));
  await bbCheck("percentile([5, 1, 3], 99)", "5", () => percentile([5, 1, 3], 99));
  await bbCheck("percentile([7, 9], 0)", "7", () => percentile([7, 9], 0));
}
bbMain();
