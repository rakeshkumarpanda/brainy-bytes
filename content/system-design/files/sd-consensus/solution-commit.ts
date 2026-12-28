// 4.4 Consensus, leases and coordination
// Assignment: Vote and commit, the two rules of Raft. The task itself stands on the page.
// The model answer. Try the practice file first.
// From the Brainy Bytes System Design subject.
// Run it with node solution-commit.ts (Node.js 22.18 or newer).

function mayVote(voter: number[], candidate: number[]): boolean {
  const mine = voter.at(-1) ?? 0, yours = candidate.at(-1) ?? 0;      // the terms of the last entries
  return mine === yours ? candidate.length >= voter.length : yours > mine;
}

function commit(leader: number[], stored: number[], term: number): number {
  const need = Math.floor(stored.length / 2) + 1;
  for (let position = leader.length; position > 0; position--) {
    const copies = stored.filter(s => s >= position).length;
    if (copies >= need && leader[position - 1] === term) return position;
  }
  return 0;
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
  await bbCheck("mayVote([1, 1, 2], [1, 1, 1, 1])", "false", () => mayVote([1, 1, 2], [1, 1, 1, 1]));
  await bbCheck("mayVote([1, 1, 2], [1, 1, 2])", "true", () => mayVote([1, 1, 2], [1, 1, 2]));
  await bbCheck("mayVote([], [])", "true", () => mayVote([], []));
  await bbCheck("commit([1, 1, 2, 2], [4, 3, 3, 1, 1], 2)", "3", () => commit([1, 1, 2, 2], [4, 3, 3, 1, 1], 2));
  await bbCheck("commit([1, 2], [2, 2, 2, 1, 1], 3)", "0", () => commit([1, 2], [2, 2, 2, 1, 1], 3));
  await bbCheck("commit([1, 2, 3], [3, 3, 3, 1, 1], 3)", "3", () => commit([1, 2, 3], [3, 3, 3, 1, 1], 3));
  await bbCheck("commit([1, 1], [2, 2, 1, 1], 1)", "1", () => commit([1, 1], [2, 2, 1, 1], 1));
}
bbMain();
