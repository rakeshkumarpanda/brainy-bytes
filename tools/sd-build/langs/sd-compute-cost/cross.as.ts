//== starter
function crossing(costPerMillion: number, containerMonth: number, atOnce: number, seconds: number, minimum = 2): number | null {
  // your code here
  return null;
}
//== solution
function crossing(costPerMillion: number, containerMonth: number, atOnce: number, seconds: number, minimum = 2): number | null {
  for (let rate = 1; rate <= 10_000; rate++) {
    const functionCost = rate * 3600 * 730 / 1e6 * costPerMillion;
    const count = Math.max(minimum, Math.ceil(rate * seconds / atOnce));
    if (count * containerMonth < functionCost) return rate;
  }
  return null;
}
//== tests
crossing(1.87, 36.04, 20, 0.1)
crossing(16.87, 36.04, 20, 1.0)
crossing(1.87, 36.04, 20, 0.1, 6)
crossing(0.10, 36.04, 1, 0.1)
