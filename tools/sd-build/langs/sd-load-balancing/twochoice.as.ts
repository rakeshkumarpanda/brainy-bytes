//== starter
function pick(a: number, b: number, openNow: number[], errors: number[], penalty: number): number {
  // your code here
  return b;
}
//== solution
function pick(a: number, b: number, openNow: number[], errors: number[], penalty: number): number {
  const score = (s: number) => openNow[s] + errors[s] * penalty;
  return score(a) <= score(b) ? a : b;
}
//== tests
pick(0, 1, [3, 5], [0, 0], 10)
pick(0, 1, [0, 5], [2, 0], 10)
pick(1, 0, [4, 4], [0, 0], 10)
pick(2, 0, [1, 9, 0], [0, 0, 1], 0)
