// 6.6 Anatomy of a production service
// Assignment: In which order are the parts built. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-buildorder.ts (Node.js 22.18 or newer).

function buildOrder(needs: Record<string, string[]>): string[] | null {
  const left = new Set([...Object.keys(needs), ...Object.values(needs).flat()].sort());       // in alphabetical order
  const done: string[] = [];
  while (left.size > 0) {
    const next = [...left].find((part) => (needs[part] ?? []).every((need) => done.includes(need)));
    if (next === undefined) return null;
    done.push(next);
    left.delete(next);
  }
  return done;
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
  await bbCheck("buildOrder({ service: [\"repo\", \"clock\"], repo: [\"pool\"], pool: [\"config\"] })", "[\"clock\",\"config\",\"pool\",\"repo\",\"service\"]", () => buildOrder({ service: ["repo", "clock"], repo: ["pool"], pool: ["config"] }));
  await bbCheck("buildOrder({ orders: [\"invoices\"], invoices: [\"orders\"] })", "null", () => buildOrder({ orders: ["invoices"], invoices: ["orders"] }));
  await bbCheck("buildOrder({ web: [\"orders\"], admin: [\"orders\"], orders: [] })", "[\"orders\",\"admin\",\"web\"]", () => buildOrder({ web: ["orders"], admin: ["orders"], orders: [] }));
  await bbCheck("buildOrder({})", "[]", () => buildOrder({}));
}
bbMain();
