// 8.11 Design a distributed key value store
// Assignment: Which versions survive. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-siblings.ts (Node.js 22.18 or newer).

type Version = [seen: string[], value: string];

function survivors(versions: Version[]): string[] {
  const kept = new Map<string, string>();                    // the sorted names of a version -> its value
  for (const [seen, value] of versions) {
    const isOld = versions.some(([other]) => other.length > seen.length && seen.every((name) => other.includes(name)));
    if (!isOld) kept.set([...seen].sort().join(" "), value);
  }
  return [...kept.values()].sort();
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
  await bbCheck("survivors([[[\"C1\"], \"tea\"], [[\"C1\", \"C2\"], \"tea milk\"], [[\"C1\", \"C3\"], \"tea salt\"]])", "[\"tea milk\",\"tea salt\"]", () => survivors([[["C1"], "tea"], [["C1", "C2"], "tea milk"], [["C1", "C3"], "tea salt"]]));
  await bbCheck("survivors([[[\"C1\", \"C2\"], \"tea milk\"], [[\"C1\", \"C2\", \"C3\", \"C4\"], \"all\"], [[\"C3\", \"C1\"], \"tea salt\"]])", "[\"all\"]", () => survivors([[["C1", "C2"], "tea milk"], [["C1", "C2", "C3", "C4"], "all"], [["C3", "C1"], "tea salt"]]));
  await bbCheck("survivors([[[\"A1\"], \"x\"], [[\"A1\"], \"x\"]])", "[\"x\"]", () => survivors([[["A1"], "x"], [["A1"], "x"]]));
  await bbCheck("survivors([[[\"A1\"], \"x\"], [[\"B1\"], \"a\"]])", "[\"a\",\"x\"]", () => survivors([[["A1"], "x"], [["B1"], "a"]]));
  await bbCheck("survivors([])", "[]", () => survivors([]));
}
bbMain();
