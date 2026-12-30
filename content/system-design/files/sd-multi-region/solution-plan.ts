// 7.5 Several regions and disaster recovery
// Assignment: Choose the way back. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-plan.ts (Node.js 22.18 or newer).

function wayBack(backups: number[], gap: number | null, mistake: number): [backup: number, reached: number] | null {
  const target = mistake - 1;
  const usable = backups.filter(b => b <= target);
  if (usable.length === 0) return null;
  const base = Math.max(...usable);
  if (gap !== null && base <= gap && gap < target) return [base, gap];
  return [base, target];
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
  await bbCheck("wayBack([0, 1440], null, 2000)", "[1440,1999]", () => wayBack([0, 1440], null, 2000));
  await bbCheck("wayBack([0, 1440], 1700, 2000)", "[1440,1700]", () => wayBack([0, 1440], 1700, 2000));
  await bbCheck("wayBack([0, 1440], 900, 2000)", "[1440,1999]", () => wayBack([0, 1440], 900, 2000));
  await bbCheck("wayBack([0, 1440], null, 1440)", "[0,1439]", () => wayBack([0, 1440], null, 1440));
  await bbCheck("wayBack([500], null, 300)", "null", () => wayBack([500], null, 300));
}
bbMain();
