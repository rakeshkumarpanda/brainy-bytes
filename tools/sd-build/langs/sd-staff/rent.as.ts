//== starter
function wins(build: number, care: number, fee: number, growth: number, months: number): number {
  // your code here
  return -1;
}
//== solution
function wins(build: number, care: number, fee: number, growth: number, months: number): number {
  let built = build, rented = 0;
  for (let month = 1; month <= months; month++) {
    built += care;
    rented += fee * (1 + growth / 100) ** Math.floor((month - 1) / 12);
    if (built < rented) return month;
  }
  return 0;
}
//== tests
wins(120000, 2000, 7000, 0, 60)
wins(162000, 4500, 4000, 50, 60)
wins(162000, 4500, 4000, 0, 60)
wins(1000, 0, 2000, 10, 12)
