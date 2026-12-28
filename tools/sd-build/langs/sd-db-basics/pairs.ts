//@note The phone book is a Map. It finds a name by its number at once, as a dictionary does in Python. JavaScript compares two arrays by identity and not by content, so the program compares their texts.
// Two ways to join. The nested loop compares every pair. The hash join builds a small phone book first.
const customers: [number, string][] = [[1, "Asha"], [2, "Bilal"], [3, "Chen"], [4, "Dina"]];
const orders: [number, number][] = [[101, 1], [102, 1], [103, 2], [104, 4], [105, 2], [106, 1]];

let looks = 0;
const nested: [number, string][] = [];
for (const [orderId, customerId] of orders) {
  for (const [id, name] of customers) {
    looks++;
    if (id === customerId) nested.push([orderId, name]);
  }
}
console.log("nested loop:", JSON.stringify(nested));
console.log("  comparisons:", looks);

const phoneBook = new Map(customers);                // customer id -> name
const hashed = orders.map(([orderId, customerId]) => [orderId, phoneBook.get(customerId)]);
console.log("hash join gives the same result:", JSON.stringify(hashed) === JSON.stringify(nested));
console.log("  rows touched:", customers.length + orders.length);

const bigC = 10_000, bigO = 200_000;
const show = (n: number) => n.toLocaleString("en-US");
console.log(`with ${show(bigC)} customers and ${show(bigO)} orders: ${show(bigC * bigO)} comparisons against ${show(bigC + bigO)} rows touched`);
