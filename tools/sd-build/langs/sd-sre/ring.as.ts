//== starter
function rings(errors: number[], slo: number, long: number, short: number, limit: number): boolean | null {
  // your code here
  return null;
}
//== solution
function rings(errors: number[], slo: number, long: number, short: number, limit: number): boolean {
  const budget = 1 - slo;
  const burn = (window: number): number =>
    errors.slice(-window).reduce((sum, share) => sum + share, 0) / window / budget;
  return burn(long) >= limit - 1e-9 && burn(short) >= limit - 1e-9;
}
//== tests
rings([...Array(50).fill(0), ...Array(10).fill(1)], 0.999, 60, 5, 14.4)
rings([...Array(10).fill(1), ...Array(5).fill(0)], 0.999, 60, 5, 14.4)
rings(Array(30).fill(0.02), 0.999, 60, 5, 14.4)
rings(Array(44).fill(0.02), 0.999, 60, 5, 14.4)
rings(Array(60).fill(0.02), 0.99, 60, 5, 14.4)
