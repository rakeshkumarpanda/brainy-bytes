//== starter
// Returns the numbers that were shown, the new have, and the missing numbers.
function receive(have: number, incoming: number[]): [number[], number, number[]] {
  // your code here
  return [[], have, []];
}
//== solution
// Returns the numbers that were shown, the new have, and the missing numbers.
function receive(have: number, incoming: number[]): [number[], number, number[]] {
  const waiting = new Set<number>();
  const shown: number[] = [];
  for (const n of incoming) {
    if (n <= have || waiting.has(n)) continue;
    waiting.add(n);
    while (waiting.delete(have + 1)) {             // true if the next number was there
      have += 1;
      shown.push(have);
    }
  }
  const top = Math.max(have, ...waiting);
  const missing: number[] = [];
  for (let n = have + 1; n < top; n++) {
    if (!waiting.has(n)) missing.push(n);
  }
  return [shown, have, missing];
}
//== tests
receive(50, [51, 52, 53])
receive(50, [52, 51, 52, 54])
receive(50, [49, 50])
receive(0, [3, 2, 5])
receive(0, [3, 2, 1])
