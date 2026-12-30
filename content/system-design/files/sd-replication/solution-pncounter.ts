// 3.5 Replication
// Assignment: A counter that can be merged. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-pncounter.ts (Node.js 22.18 or newer).

type Counts = Record<string, number>;
type State = [Counts, Counts];              // plus and minus

function change(state: State, me: string, n: number): State {
  const plus = { ...state[0] }, minus = { ...state[1] };
  const side = n >= 0 ? plus : minus;
  if (n !== 0) side[me] = (side[me] ?? 0) + Math.abs(n);
  return [plus, minus];
}

function larger(x: Counts, y: Counts): Counts {
  const all = { ...x };
  for (const [device, n] of Object.entries(y)) all[device] = Math.max(all[device] ?? 0, n);
  return all;
}

function merge(a: State, b: State): State {
  return [larger(a[0], b[0]), larger(a[1], b[1])];
}

function value(state: State): number {
  const sum = (counts: Counts) => Object.values(counts).reduce((a, b) => a + b, 0);
  return sum(state[0]) - sum(state[1]);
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
  await bbCheck("value(change([{}, {}], \"a\", 5))", "5", () => value(change([{}, {}], "a", 5)));
  await bbCheck("value(change(change([{}, {}], \"a\", 5), \"a\", -7))", "-2", () => value(change(change([{}, {}], "a", 5), "a", -7)));
  await bbCheck("merge([{ a: 5 }, {}], [{ a: 3, b: 2 }, { a: 1 }])", "[{\"a\":5,\"b\":2},{\"a\":1}]", () => merge([{ a: 5 }, {}], [{ a: 3, b: 2 }, { a: 1 }]));
  await bbCheck("value(merge(merge([{ a: 5 }, {}], [{ b: 2 }, { b: 1 }]), [{ b: 2 }, { b: 1 }]))", "6", () => value(merge(merge([{ a: 5 }, {}], [{ b: 2 }, { b: 1 }]), [{ b: 2 }, { b: 1 }])));
  await bbCheck("((s: State) => [change(s, \"a\", 1), s][1])([{ a: 1 }, {}])", "[{\"a\":1},{}]", () => ((s: State) => [change(s, "a", 1), s][1])([{ a: 1 }, {}]));
}
bbMain();
