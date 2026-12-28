// 7.7 Compute, autoscaling and cost
// Program "unit" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node unit.ts (Node.js 22.18 or newer).

// From a pile of bills to one number that means something: the cost of one order.
type Line = [team: string | null, kind: string, dollars: number];

const bill: Line[] = [["orders", "server", 5200], ["orders", "database", 3900], ["search", "server", 2600], ["photos", "traffic", 3100],
  ["shared", "network", 1500], [null, "server", 1700]];              // team tag, kind, dollars in this month
const sum = (numbers: number[]): number => numbers.reduce((a, b) => a + b, 0);
const total = sum(bill.map(([, , dollars]) => dollars));
const months = [
  { month: "May", orders: 400_000, dollars: 16_000 },
  { month: "June", orders: 520_000, dollars: total },
];
for (const { month, orders, dollars } of months) {
  console.log(`${month}: ${dollars} dollars, ${orders} orders, ${(100 * dollars / orders).toFixed(2)} cents per order`);
}

const direct = new Map<string | null, number>();
for (const [team, , dollars] of bill) direct.set(team, (direct.get(team) ?? 0) + dollars);
const unknown = direct.get(null) ?? 0, shared = direct.get("shared") ?? 0;
direct.delete(null);
direct.delete("shared");
console.log(`without a tag: ${(100 * unknown / total).toFixed(0)}% of the bill`);
const base = sum([...direct.values()]);
for (const [team, dollars] of direct) {
  const part = shared * dollars / base;                              // shared costs follow the direct ones
  console.log(`${team}: ${dollars} + ${part.toFixed(0)} shared = ${(dollars + part).toFixed(0)}`);
}
