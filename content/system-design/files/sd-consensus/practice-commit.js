// 4.4 Consensus, leases and coordination
// Assignment: Vote and commit, the two rules of Raft. The task itself stands on the page.
// Fill in the function, then run this file.
// From the Brainy Bytes System Design subject.
// Run it with node practice-commit.js (Node.js 22 or newer).

function mayVote(voter, candidate) {
  // your code here
  return true;
}

function commit(leader, stored, term) {
  // your code here
  return 0;
}

function bbShow(v) {
  const plain = (k, x) => x instanceof Map ? Object.fromEntries(x) : x instanceof Set ? [...x] : typeof x === 'bigint' ? Number(x) : x;
  const s = JSON.stringify(v, plain);
  return s === undefined ? 'null' : s;
}
async function bbCheck(call, want, test) {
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
