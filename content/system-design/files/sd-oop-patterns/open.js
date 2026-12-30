// 8.13 Object oriented design and patterns
// Program "open" in JavaScript, from the Brainy Bytes System Design subject.
// Run it with node open.js (Node.js 22 or newer).

// Prices by kind of guest. A new kind is a new class and one more entry, and total() is never opened again.

class FullPrice {
  name = "guest";
  price(cents) { return cents; }
}

class StudentPrice {
  name = "student";
  price(cents) { return Math.floor(cents * 70 / 100); }
}

class StaffPrice {
  name = "staff";
  price(cents) { return Math.max(0, cents - 200); }
}

const RULES = new Map();
for (const rule of [new FullPrice(), new StudentPrice(), new StaffPrice()]) RULES.set(rule.name, rule);

function total(kind, dishes) {
  const rule = RULES.get(kind);
  if (!rule) throw new Error(`no price rule for ${kind}`);
  return dishes.reduce((sum, cents) => sum + rule.price(cents), 0);
}

const lunch = [650, 250];
for (const kind of ["guest", "student", "staff"]) {
  console.log(kind.padEnd(8) + String(total(kind, lunch)).padStart(5));
}

class HappyHour {                    // added on Friday, in a new file
  name = "happy";
  price(cents) { return Math.floor(cents / 2); }
}

RULES.set("happy", new HappyHour());
console.log("happy".padEnd(8) + String(total("happy", lunch)).padStart(5));
