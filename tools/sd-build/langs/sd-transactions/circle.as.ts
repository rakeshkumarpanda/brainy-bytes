//== starter
type Transaction = [reads: string, writes: string];   // every letter is the name of a row

function order(transactions: Transaction[]): number[] | null {
  // your code here
  return transactions.map((_, i) => i);
}
//== solution
type Transaction = [reads: string, writes: string];   // every letter is the name of a row

const share = (a: string, b: string): boolean => [...a].some(row => b.includes(row));

function order(transactions: Transaction[]): number[] | null {
  const before = transactions.map(() => new Set<number>());           // who must run before each one
  for (const [a, [reads, mine]] of transactions.entries()) {
    for (const [b, [, writes]] of transactions.entries()) {
      if (a === b) continue;
      if (share(mine, writes)) return null;
      if (share(reads, writes)) before[b].add(a);
    }
  }
  const result: number[] = [];
  while (result.length < transactions.length) {
    const next = before.findIndex((needs, i) => !result.includes(i) && [...needs].every(n => result.includes(n)));
    if (next < 0) return null;                                        // everybody waits for somebody else: a circle
    result.push(next);
  }
  return result;
}
//== tests
order([["xy", "x"], ["xy", "y"]])
order([["y", "a"], ["z", "y"], ["", "z"]])
order([["", "z"], ["z", "y"], ["y", "a"]])
order([["a", "a"], ["b", "b"]])
order([["", "x"], ["", "x"]])
order([["b", "a"], ["c", "b"], ["a", "c"]])
