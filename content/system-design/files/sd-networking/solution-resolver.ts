// 1.2 Networking that changes designs
// Assignment: A caching resolver. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-resolver.ts (Node.js 22.18 or newer).

function upstreamQueries(lookups: [number, string][], ttl: number): number {
  const expires = new Map<string, number>();
  let count = 0;
  for (const [t, name] of lookups) {
    if (t < (expires.get(name) ?? -1)) continue;
    expires.set(name, t + ttl);
    count++;
  }
  return count;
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
  await bbCheck("upstreamQueries([[0, \"a\"], [1, \"a\"], [3, \"b\"], [4, \"a\"], [6, \"a\"], [7, \"b\"], [12, \"a\"]], 5)", "4", () => upstreamQueries([[0, "a"], [1, "a"], [3, "b"], [4, "a"], [6, "a"], [7, "b"], [12, "a"]], 5));
  await bbCheck("upstreamQueries([[0, \"a\"], [59, \"a\"], [60, \"a\"]], 60)", "2", () => upstreamQueries([[0, "a"], [59, "a"], [60, "a"]], 60));
  await bbCheck("upstreamQueries([], 30)", "0", () => upstreamQueries([], 30));
  await bbCheck("upstreamQueries([[0, \"x\"], [0, \"y\"], [0, \"x\"]], 1)", "2", () => upstreamQueries([[0, "x"], [0, "y"], [0, "x"]], 1));
}
bbMain();
