//== starter
function mayVote(voter: number[], candidate: number[]): boolean {
  // your code here
  return true;
}

function commit(leader: number[], stored: number[], term: number): number {
  // your code here
  return 0;
}
//== solution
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
//== tests
mayVote([1, 1, 2], [1, 1, 1, 1])
mayVote([1, 1, 2], [1, 1, 2])
mayVote([], [])
commit([1, 1, 2, 2], [4, 3, 3, 1, 1], 2)
commit([1, 2], [2, 2, 2, 1, 1], 3)
commit([1, 2, 3], [3, 3, 3, 1, 1], 3)
commit([1, 1], [2, 2, 1, 1], 1)
