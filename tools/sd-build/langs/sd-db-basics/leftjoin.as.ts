//== starter
function leftJoin(customers: [number, string][], orders: [number, number][]): [string, number | null][] {
  // your code here
  return [];
}
//== solution
function leftJoin(customers: [number, string][], orders: [number, number][]): [string, number | null][] {
  const byCustomer = new Map<number, number[]>();
  for (const [orderId, customerId] of orders) {
    if (!byCustomer.has(customerId)) byCustomer.set(customerId, []);
    byCustomer.get(customerId)!.push(orderId);
  }
  const result: [string, number | null][] = [];
  for (const [id, name] of customers) {
    for (const orderId of byCustomer.get(id) ?? [null]) result.push([name, orderId]);
  }
  return result;
}
//== tests
leftJoin([[1, "Asha"], [2, "Bilal"], [3, "Chen"]], [[100, 1], [101, 1], [102, 2]])
leftJoin([[5, "Dina"]], [])
leftJoin([[1, "A"], [2, "B"]], [[9, 2], [8, 7], [7, 2]])
leftJoin([], [[1, 1]])
