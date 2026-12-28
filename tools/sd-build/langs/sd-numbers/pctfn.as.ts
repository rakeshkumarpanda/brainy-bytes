//== starter
function percentile(values: number[], p: number): number {
  // your code here
  return 0;
}
//== solution
function percentile(values: number[], p: number): number {
  const ordered = [...values].sort((a, b) => a - b);
  const rank = Math.max(1, Math.ceil(p * ordered.length / 100));
  return ordered[rank - 1];
}
//== tests
percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)
percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)
percentile([5, 1, 3], 99)
percentile([7, 9], 0)
