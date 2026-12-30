// 7.1 Observability: seeing inside a running system
// Assignment: A percentile from buckets. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-quantile.ts (Node.js 22.18 or newer).

function quantile(q: number, bounds: number[], counts: number[]): number | null {
  const rank = q * counts[counts.length - 1];
  const i = counts.findIndex((n) => n >= rank && n > 0);
  if (i < 0) return null;
  const low = i > 0 ? bounds[i - 1] : 0;
  const below = i > 0 ? counts[i - 1] : 0;
  const value = low + ((bounds[i] - low) * (rank - below)) / (counts[i] - below);
  return Math.round(value * 10) / 10;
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
  await bbCheck("quantile(0.99, [25, 50, 100, 500, 1000], [1178, 1180, 1180, 1180, 1200])", "700", () => quantile(0.99, [25, 50, 100, 500, 1000], [1178, 1180, 1180, 1180, 1200]));
  await bbCheck("quantile(0.5, [100, 200], [50, 100])", "100", () => quantile(0.5, [100, 200], [50, 100]));
  await bbCheck("quantile(0.75, [100, 200], [50, 100])", "150", () => quantile(0.75, [100, 200], [50, 100]));
  await bbCheck("quantile(0.5, [100], [0])", "null", () => quantile(0.5, [100], [0]));
  await bbCheck("quantile(0.1, [10, 20], [100, 100])", "1", () => quantile(0.1, [10, 20], [100, 100]));
}
bbMain();
