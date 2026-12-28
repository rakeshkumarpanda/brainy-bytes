// 7.2 SLOs, incidents and postmortems
// Assignment: Refuse the old plan. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-plans.ts (Node.js 22.18 or newer).

type Write = [plan: number, action: "set" | "clean"];

function apply(writes: Write[]): [active: number, deleted: number[]] {
  let active = 0;
  const known = new Set<number>(), deleted = new Set<number>();
  for (const [plan, action] of writes) {
    if (action === "set") {
      known.add(plan);
      if (plan > active) active = plan;
    } else {
      for (const old of [...known].filter(p => p < plan && p !== active)) {
        deleted.add(old);
        known.delete(old);
      }
    }
  }
  return [active, [...deleted].sort((a, b) => a - b)];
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
  await bbCheck("apply([[1, \"set\"], [4, \"set\"], [2, \"set\"], [4, \"clean\"]])", "[4,[1,2]]", () => apply([[1, "set"], [4, "set"], [2, "set"], [4, "clean"]]));
  await bbCheck("apply([[1, \"set\"], [3, \"clean\"]])", "[1,[]]", () => apply([[1, "set"], [3, "clean"]]));
  await bbCheck("apply([[2, \"set\"], [1, \"set\"]])", "[2,[]]", () => apply([[2, "set"], [1, "set"]]));
  await bbCheck("apply([])", "[0,[]]", () => apply([]));
  await bbCheck("apply([[1, \"set\"], [2, \"set\"], [3, \"set\"], [3, \"clean\"], [5, \"set\"], [5, \"clean\"]])", "[5,[1,2,3]]", () => apply([[1, "set"], [2, "set"], [3, "set"], [3, "clean"], [5, "set"], [5, "clean"]]));
}
bbMain();
