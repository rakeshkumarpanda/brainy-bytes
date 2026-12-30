//== starter
type Counts = Record<string, number>;
type State = [Counts, Counts];              // plus and minus

function change(state: State, me: string, n: number): State {
  // your code here
  return state;
}

function merge(a: State, b: State): State {
  // your code here
  return a;
}

function value(state: State): number {
  // your code here
  return 0;
}
//== solution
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
//== tests
value(change([{}, {}], "a", 5))
value(change(change([{}, {}], "a", 5), "a", -7))
merge([{ a: 5 }, {}], [{ a: 3, b: 2 }, { a: 1 }])
value(merge(merge([{ a: 5 }, {}], [{ b: 2 }, { b: 1 }]), [{ b: 2 }, { b: 1 }]))
((s: State) => [change(s, "a", 1), s][1])([{ a: 1 }, {}])
