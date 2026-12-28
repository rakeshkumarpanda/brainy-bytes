//== starter
function quantile(q: number, bounds: number[], counts: number[]): number | null {
  // Math.round(x * 10) / 10 rounds to one decimal.
  return null;
}
//== solution
function quantile(q: number, bounds: number[], counts: number[]): number | null {
  const rank = q * counts[counts.length - 1];
  const i = counts.findIndex((n) => n >= rank && n > 0);
  if (i < 0) return null;
  const low = i > 0 ? bounds[i - 1] : 0;
  const below = i > 0 ? counts[i - 1] : 0;
  const value = low + ((bounds[i] - low) * (rank - below)) / (counts[i] - below);
  return Math.round(value * 10) / 10;
}
//== tests
quantile(0.99, [25, 50, 100, 500, 1000], [1178, 1180, 1180, 1180, 1200])
quantile(0.5, [100, 200], [50, 100])
quantile(0.75, [100, 200], [50, 100])
quantile(0.5, [100], [0])
quantile(0.1, [10, 20], [100, 100])
