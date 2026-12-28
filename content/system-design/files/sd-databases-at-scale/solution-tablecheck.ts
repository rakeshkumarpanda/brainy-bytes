// 3.7 Databases at scale
// Assignment: Which tables are in danger. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-tablecheck.ts (Node.js 22.18 or newer).

type Table = { name: string; rows: number; dead: number; age: number; scale?: number };   // without a scale it is 0.2

function inDanger(tables: Table[], oldestTxMinutes: number): string[] {
  const out: string[] = [];
  let dirty = false;
  for (const { name, rows, dead, age, scale = 0.2 } of tables) {
    const due = dead > 50 + scale * rows;
    const bloated = dead > rows;
    dirty ||= due || bloated;
    if (due) out.push(`${name}: vacuum due`);
    if (bloated) out.push(`${name}: bloated`);
    if (age > 500_000_000) out.push(`${name}: freeze now`);
  }
  if (dirty && oldestTxMinutes > 30) out.push("close the old transaction first");
  return out;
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
  await bbCheck("inDanger([{ name: \"a\", rows: 1000, dead: 250, age: 5 }], 0)", "[]", () => inDanger([{ name: "a", rows: 1000, dead: 250, age: 5 }], 0));
  await bbCheck("inDanger([{ name: \"a\", rows: 1000, dead: 251, age: 5 }], 0)", "[\"a: vacuum due\"]", () => inDanger([{ name: "a", rows: 1000, dead: 251, age: 5 }], 0));
  await bbCheck("inDanger([{ name: \"a\", rows: 10, dead: 40, age: 5 }], 90)", "[\"a: bloated\",\"close the old transaction first\"]", () => inDanger([{ name: "a", rows: 10, dead: 40, age: 5 }], 90));
  await bbCheck("inDanger([{ name: \"big\", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: 0.01 }], 5)", "[\"big: vacuum due\",\"big: freeze now\"]", () => inDanger([{ name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: 0.01 }], 5));
  await bbCheck("inDanger([{ name: \"x\", rows: 100, dead: 0, age: 500_000_001 }], 90)", "[\"x: freeze now\"]", () => inDanger([{ name: "x", rows: 100, dead: 0, age: 500_000_001 }], 90));
}
bbMain();
