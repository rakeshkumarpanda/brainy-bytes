// 8.13 Object oriented design and patterns
// Program "open" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node open.ts (Node.js 22.18 or newer).

// Prices by kind of guest. A new kind is a new class and one more entry, and total() is never opened again.
interface PriceRule {
  name: string;
  price(cents: number): number;
}

class FullPrice implements PriceRule {
  name = "guest";
  price(cents: number): number { return cents; }
}

class StudentPrice implements PriceRule {
  name = "student";
  price(cents: number): number { return Math.floor(cents * 70 / 100); }
}

class StaffPrice implements PriceRule {
  name = "staff";
  price(cents: number): number { return Math.max(0, cents - 200); }
}

const RULES = new Map<string, PriceRule>();
for (const rule of [new FullPrice(), new StudentPrice(), new StaffPrice()]) RULES.set(rule.name, rule);

function total(kind: string, dishes: number[]): number {
  const rule = RULES.get(kind);
  if (!rule) throw new Error(`no price rule for ${kind}`);
  return dishes.reduce((sum, cents) => sum + rule.price(cents), 0);
}

const lunch = [650, 250];
for (const kind of ["guest", "student", "staff"]) {
  console.log(kind.padEnd(8) + String(total(kind, lunch)).padStart(5));
}

class HappyHour implements PriceRule {                    // added on Friday, in a new file
  name = "happy";
  price(cents: number): number { return Math.floor(cents / 2); }
}

RULES.set("happy", new HappyHour());
console.log("happy".padEnd(8) + String(total("happy", lunch)).padStart(5));
