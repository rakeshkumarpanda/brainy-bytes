//== starter
function peakQps(dau: number, actionsEach: number, peakFactor: number): number {
  // your code here
  return 0;
}
//== solution
function peakQps(dau: number, actionsEach: number, peakFactor: number): number {
  const perDay = dau * actionsEach;
  return Math.round(perDay / 86_400 * peakFactor);
}
//== tests
peakQps(50_000_000, 2, 3)
peakQps(86_400, 1, 1)
peakQps(1_000_000, 10, 2)
peakQps(200_000_000, 40, 3)
