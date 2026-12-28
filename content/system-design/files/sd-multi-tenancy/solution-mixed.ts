// 6.5 Multi-tenancy: many customers on one system
// Assignment: Which keys mix customers?. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-mixed.ts (Node.js 22.18 or newer).

type Entry = [tenant: string, action: "set" | "get", key: string];

function mixed(log: Entry[]): string[] {
  const last = new Map<string, string>();
  const bad = new Set<string>();
  for (const [tenant, action, key] of log) {
    if (action === "set") last.set(key, tenant);
    else if (last.has(key) && last.get(key) !== tenant) bad.add(key);
  }
  return [...bad].sort();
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
  await bbCheck("mixed([[\"north\", \"set\", \"total\"], [\"south\", \"get\", \"total\"]])", "[\"total\"]", () => mixed([["north", "set", "total"], ["south", "get", "total"]]));
  await bbCheck("mixed([[\"north\", \"set\", \"n:total\"], [\"south\", \"set\", \"s:total\"], [\"north\", \"get\", \"n:total\"], [\"south\", \"get\", \"s:total\"]])", "[]", () => mixed([["north", "set", "n:total"], ["south", "set", "s:total"], ["north", "get", "n:total"], ["south", "get", "s:total"]]));
  await bbCheck("mixed([[\"north\", \"set\", \"a\"], [\"south\", \"set\", \"a\"], [\"south\", \"get\", \"a\"]])", "[]", () => mixed([["north", "set", "a"], ["south", "set", "a"], ["south", "get", "a"]]));
  await bbCheck("mixed([[\"north\", \"set\", \"b\"], [\"south\", \"set\", \"b\"], [\"north\", \"get\", \"b\"], [\"south\", \"get\", \"c\"], [\"x\", \"set\", \"a\"], [\"y\", \"get\", \"a\"], [\"y\", \"get\", \"a\"]])", "[\"a\",\"b\"]", () => mixed([["north", "set", "b"], ["south", "set", "b"], ["north", "get", "b"], ["south", "get", "c"], ["x", "set", "a"], ["y", "get", "a"], ["y", "get", "a"]]));
  await bbCheck("mixed([])", "[]", () => mixed([]));
}
bbMain();
