// 6.6 Anatomy of a production service
// Assignment: What to answer to the doctor. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-probes.ts (Node.js 22.18 or newer).

type State = { started: boolean; stuck: boolean; database: boolean; leaving: boolean };

function probe(kind: "live" | "ready", state: State): number {
  const ok = kind === "live" ? !state.stuck : state.started && !state.stuck && !state.leaving;
  return ok ? 200 : 503;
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
  await bbCheck("probe(\"live\", { started: true, stuck: false, database: false, leaving: false })", "200", () => probe("live", { started: true, stuck: false, database: false, leaving: false }));
  await bbCheck("probe(\"live\", { started: true, stuck: true, database: true, leaving: false })", "503", () => probe("live", { started: true, stuck: true, database: true, leaving: false }));
  await bbCheck("probe(\"ready\", { started: false, stuck: false, database: true, leaving: false })", "503", () => probe("ready", { started: false, stuck: false, database: true, leaving: false }));
  await bbCheck("probe(\"ready\", { started: true, stuck: false, database: false, leaving: false })", "200", () => probe("ready", { started: true, stuck: false, database: false, leaving: false }));
  await bbCheck("probe(\"ready\", { started: true, stuck: false, database: true, leaving: true })", "503", () => probe("ready", { started: true, stuck: false, database: true, leaving: true }));
}
bbMain();
