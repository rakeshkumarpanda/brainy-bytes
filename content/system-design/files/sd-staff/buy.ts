// 8.15 Staff level design
// Program "buy" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node buy.ts (Node.js 22.18 or newer).

// Build or buy, as money over time. All inputs are assumptions of the example. Change them, that is what the program is for.
const PERSON_MONTH = 9_000;                           // euros for one engineer and month, with everything around it

// people for the first months, then a part of a person for ever
function build(months: number, people: number, first: number, care: number): number[] {
  return Array.from({ length: months }, (_, i) => {
    const m = i + 1;
    return Math.round(PERSON_MONTH * (people * Math.min(m, first) + care * Math.max(0, m - first)));
  });
}

// one person connects it, then a fee that grows with our use
function buy(months: number, fee: number, growth: number, connect: number): number[] {
  let total = PERSON_MONTH * connect;
  return Array.from({ length: months }, (_, m) => {
    total += fee * (1 + growth) ** Math.floor(m / 12);
    return Math.round(total);
  });
}

/** The first month in which building is cheaper in total. */
function crossing(a: number[], b: number[]): number | string {
  return a.findIndex((x, i) => x < b[i]) + 1 || "none";
}

const money = (n: number): string => n.toLocaleString("en-US");

const made = build(60, 3, 6, 0.5);
for (const growth of [0, 0.5, 1]) {
  const bought = buy(60, 4_000, growth, 1);
  console.log(`fee grows ${`${growth * 100}%`.padStart(4)} a year: after 5 years built ${money(made[59]).padStart(9)}  `
    + `bought ${money(bought[59]).padStart(9)}  building wins from month ${crossing(made, bought)}`);
}

const late = build(60, 3, 9, 1);
const bought = buy(60, 4_000, 0.5, 1);
console.log(`built late and with a full person of care: ${money(late[59])}, building wins from month ${crossing(late, bought)}`);
