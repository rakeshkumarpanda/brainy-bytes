// 8.15 Staff level design
// Assignment: From which month on is building cheaper. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-rent.ts (Node.js 22.18 or newer).

function wins(build: number, care: number, fee: number, growth: number, months: number): number {
  let built = build, rented = 0;
  for (let month = 1; month <= months; month++) {
    built += care;
    rented += fee * (1 + growth / 100) ** Math.floor((month - 1) / 12);
    if (built < rented) return month;
  }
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
  await bbCheck("wins(120000, 2000, 7000, 0, 60)", "25", () => wins(120000, 2000, 7000, 0, 60));
  await bbCheck("wins(162000, 4500, 4000, 50, 60)", "47", () => wins(162000, 4500, 4000, 50, 60));
  await bbCheck("wins(162000, 4500, 4000, 0, 60)", "0", () => wins(162000, 4500, 4000, 0, 60));
  await bbCheck("wins(1000, 0, 2000, 10, 12)", "1", () => wins(1000, 0, 2000, 10, 12));
}
bbMain();
