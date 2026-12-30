//== starter
type Day = [total: number, bad: number];

function budgetLeft(slo: number, days: Day[]): number {
  // your code here. Number(x.toFixed(3)) leaves 3 decimals
  return 0;
}
//== solution
type Day = [total: number, bad: number];

function budgetLeft(slo: number, days: Day[]): number {
  const total = days.reduce((sum, [requests]) => sum + requests, 0);
  const bad = days.reduce((sum, [, failed]) => sum + failed, 0);
  if (total === 0) return 1;
  const budget = (1 - slo) * total;
  return Number(((budget - bad) / budget).toFixed(3));
}
//== tests
budgetLeft(0.999, [[1000000, 300], [1000000, 200]])
budgetLeft(0.999, [[1000, 3]])
budgetLeft(0.99, [[500, 0], [500, 5]])
budgetLeft(0.999, [])
