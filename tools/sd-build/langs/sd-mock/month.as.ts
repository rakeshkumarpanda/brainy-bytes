//== starter
type Report = [id: string, customer: string, month: number, calls: number, late: number];

function bills(reports: Report[], wait: number): [customer: string, month: number, calls: number][] {
  // your code here
  return [["?", 0, 0]];
}
//== solution
type Report = [id: string, customer: string, month: number, calls: number, late: number];

function bills(reports: Report[], wait: number): [customer: string, month: number, calls: number][] {
  const seen = new Set<string>();
  const sums = new Map<string, Map<number, number>>();       // customer -> month -> calls
  for (const [id, customer, used, calls, late] of reports) {
    if (seen.has(id)) continue;
    seen.add(id);
    const month = late <= wait ? used : used + 1;
    const bill = sums.get(customer) ?? new Map<number, number>();
    bill.set(month, (bill.get(month) ?? 0) + calls);
    sums.set(customer, bill);
  }
  const rows = [...sums].flatMap(([customer, bill]) =>
    [...bill].map(([month, calls]): [string, number, number] => [customer, month, calls]));
  return rows.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : a[1] - b[1]));
}
//== tests
bills([["a", "Kaya", 3, 500, 0], ["a", "Kaya", 3, 500, 1], ["b", "Kaya", 3, 200, 9]], 3)
bills([["a", "Kaya", 3, 500, 2], ["b", "Ortiz", 3, 100, 0], ["c", "Kaya", 4, 50, 0]], 3)
bills([["a", "Kaya", 3, 500, 5], ["b", "Kaya", 4, 70, 0]], 0)
bills([], 3)
