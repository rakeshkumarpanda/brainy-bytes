// 6.8 Monolith to microservices and back
// Assignment: Find the circle between modules. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-circle.ts (Node.js 22.18 or newer).

function circle(uses: Record<string, string[]>): string[] {
  function reach(start: string): Set<string> {
    const seen = new Set<string>();
    const todo = [...(uses[start] ?? [])];
    while (todo.length > 0) {
      const m = todo.pop()!;
      if (!seen.has(m)) {
        seen.add(m);
        todo.push(...(uses[m] ?? []));
      }
    }
    return seen;
  }
  return Object.keys(uses).filter((m) => reach(m).has(m)).sort();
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
  await bbCheck("circle({orders: [\"catalogue\"], payment: [\"orders\"], catalogue: []})", "[]", () => circle({orders: ["catalogue"], payment: ["orders"], catalogue: []}));
  await bbCheck("circle({orders: [\"payment\"], payment: [\"orders\"], reports: [\"orders\"]})", "[\"orders\",\"payment\"]", () => circle({orders: ["payment"], payment: ["orders"], reports: ["orders"]}));
  await bbCheck("circle({a: [\"b\"], b: [\"c\"], c: [\"a\"], d: [\"d\"]})", "[\"a\",\"b\",\"c\",\"d\"]", () => circle({a: ["b"], b: ["c"], c: ["a"], d: ["d"]}));
  await bbCheck("circle({a: [\"x\"]})", "[]", () => circle({a: ["x"]}));
}
bbMain();
