// 7.8 Security and privacy architecture
// Assignment: Plan the deletion of one person. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-forget.ts (Node.js 22.18 or newer).

type Place = [name: string, canChange: boolean, encrypted: boolean];

function plan(places: Place[], keyBackupDays: number): [actions: [string, string][], days: number] {
  const actions = places.map(([name, canChange, encrypted]): [string, string] =>
    [name, canChange ? "delete" : encrypted ? "shred" : "wait"]);
  const shredded = actions.some(([, action]) => action === "shred");
  return [actions, shredded ? keyBackupDays : 0];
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
  await bbCheck("plan([[\"database\", true, true], [\"event log\", false, true], [\"search\", true, false], [\"old archive\", false, false]], 7)", "[[[\"database\",\"delete\"],[\"event log\",\"shred\"],[\"search\",\"delete\"],[\"old archive\",\"wait\"]],7]", () => plan([["database", true, true], ["event log", false, true], ["search", true, false], ["old archive", false, false]], 7));
  await bbCheck("plan([[\"database\", true, false]], 7)", "[[[\"database\",\"delete\"]],0]", () => plan([["database", true, false]], 7));
  await bbCheck("plan([], 7)", "[[],0]", () => plan([], 7));
  await bbCheck("plan([[\"backup\", false, true]], 0)", "[[[\"backup\",\"shred\"]],0]", () => plan([["backup", false, true]], 0));
}
bbMain();
