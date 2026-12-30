// 5.3 Sagas, durable execution, event sourcing and CQRS
// Assignment: Replay a journal. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-replay.ts (Node.js 22.18 or newer).

/** The journal goes from the number of a step to its name: { 1: "a", 2: "b" } */
type Journal = Record<number, string>;

function run(program: string[], journal: Journal, crash?: number): [calls: string[], journal: Journal, end: string] {
  const calls: string[] = [], notes = { ...journal };
  for (const [i, name] of program.entries()) {
    const nr = i + 1;
    if (nr in notes) {
      if (notes[nr] !== name) return [calls, notes, "mismatch"];
      continue;
    }
    calls.push(name);
    if (nr === crash) return [calls, notes, "dead"];
    notes[nr] = name;
  }
  return [calls, notes, "done"];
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
  await bbCheck("run([\"a\", \"b\"], {})", "[[\"a\",\"b\"],{\"1\":\"a\",\"2\":\"b\"},\"done\"]", () => run(["a", "b"], {}));
  await bbCheck("run([\"a\", \"b\", \"c\"], {}, 2)", "[[\"a\",\"b\"],{\"1\":\"a\"},\"dead\"]", () => run(["a", "b", "c"], {}, 2));
  await bbCheck("run([\"a\", \"b\", \"c\"], { 1: \"a\" })", "[[\"b\",\"c\"],{\"1\":\"a\",\"2\":\"b\",\"3\":\"c\"},\"done\"]", () => run(["a", "b", "c"], { 1: "a" }));
  await bbCheck("run([\"x\", \"a\", \"b\"], { 1: \"a\" })", "[[],{\"1\":\"a\"},\"mismatch\"]", () => run(["x", "a", "b"], { 1: "a" }));
  await bbCheck("run([\"a\", \"b\"], { 1: \"a\", 2: \"b\" }, 1)", "[[],{\"1\":\"a\",\"2\":\"b\"},\"done\"]", () => run(["a", "b"], { 1: "a", 2: "b" }, 1));
}
bbMain();
