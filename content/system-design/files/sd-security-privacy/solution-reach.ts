// 7.8 Security and privacy architecture
// Assignment: What can a stolen part reach. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-reach.ts (Node.js 22.18 or newer).

type Rights = Record<string, string[]>;

function reach(rights: Rights, start: string): string[] {
  const seen = new Set([start]);
  for (const part of seen) {                          // a loop over a Set also visits what is added on the way
    for (const next of rights[part] ?? []) seen.add(next);
  }
  seen.delete(start);
  return [...seen].sort();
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
  await bbCheck("reach({ web: [\"orders\"], orders: [\"db\", \"queue\"], queue: [], db: [], salaries: [\"db\"] }, \"web\")", "[\"db\",\"orders\",\"queue\"]", () => reach({ web: ["orders"], orders: ["db", "queue"], queue: [], db: [], salaries: ["db"] }, "web"));
  await bbCheck("reach({ web: [], orders: [\"db\"], db: [] }, \"web\")", "[]", () => reach({ web: [], orders: ["db"], db: [] }, "web"));
  await bbCheck("reach({ a: [\"b\"], b: [\"c\"], c: [\"a\"] }, \"a\")", "[\"b\",\"c\"]", () => reach({ a: ["b"], b: ["c"], c: ["a"] }, "a"));
  await bbCheck("reach({ build: [\"registry\", \"secrets\"], secrets: [\"db\", \"payments\"] }, \"build\")", "[\"db\",\"payments\",\"registry\",\"secrets\"]", () => reach({ build: ["registry", "secrets"], secrets: ["db", "payments"] }, "build"));
}
bbMain();
