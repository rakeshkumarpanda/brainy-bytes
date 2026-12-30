//== starter
type Table = { name: string; rows: number; dead: number; age: number; scale?: number };   // without a scale it is 0.2

function inDanger(tables: Table[], oldestTxMinutes: number): string[] {
  // your code here
  return [];
}
//== solution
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
//== tests
inDanger([{ name: "a", rows: 1000, dead: 250, age: 5 }], 0)
inDanger([{ name: "a", rows: 1000, dead: 251, age: 5 }], 0)
inDanger([{ name: "a", rows: 10, dead: 40, age: 5 }], 90)
inDanger([{ name: "big", rows: 1_000_000, dead: 20_000, age: 600_000_000, scale: 0.01 }], 5)
inDanger([{ name: "x", rows: 100, dead: 0, age: 500_000_001 }], 90)
