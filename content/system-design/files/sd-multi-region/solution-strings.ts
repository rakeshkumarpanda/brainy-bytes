// 7.5 Several regions and disaster recovery
// Assignment: Pull at the hidden strings. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-strings.ts (Node.js 22.18 or newer).

function brokenSteps(steps: string[], needs: Record<string, string[]>, dead: Set<string>): string[] {
  function hit(name: string): boolean {
    const seen = new Set<string>(), todo = [name];
    while (todo.length > 0) {
      const x = todo.pop()!;
      if (dead.has(x)) return true;
      if (seen.has(x)) continue;
      seen.add(x);
      todo.push(...(needs[x] ?? []));
    }
    return false;
  }
  return steps.filter(hit);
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
  await bbCheck("brokenSteps([\"login\", \"promote\", \"dns\"], { login: [\"idp\"], idp: [\"db-a\"], dns: [\"control\"] }, new Set([\"db-a\"]))", "[\"login\"]", () => brokenSteps(["login", "promote", "dns"], { login: ["idp"], idp: ["db-a"], dns: ["control"] }, new Set(["db-a"])));
  await bbCheck("brokenSteps([\"login\", \"promote\", \"dns\"], { login: [\"idp\"], idp: [\"db-a\"], dns: [\"control\"] }, new Set([\"db-a\", \"control\"]))", "[\"login\",\"dns\"]", () => brokenSteps(["login", "promote", "dns"], { login: ["idp"], idp: ["db-a"], dns: ["control"] }, new Set(["db-a", "control"])));
  await bbCheck("brokenSteps([\"a\"], { a: [\"b\"], b: [\"a\"] }, new Set([\"c\"]))", "[]", () => brokenSteps(["a"], { a: ["b"], b: ["a"] }, new Set(["c"])));
  await bbCheck("brokenSteps([\"a\", \"b\"], {}, new Set([\"b\"]))", "[\"b\"]", () => brokenSteps(["a", "b"], {}, new Set(["b"])));
}
bbMain();
