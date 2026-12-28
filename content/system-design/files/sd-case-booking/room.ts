// 8.6 Design ticket booking and flash sales
// Program "room" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node room.ts (Node.js 22.18 or newer).

// A waiting room: two million people come at the opening, and the shop can serve only some of them at a time.
const visit = 180;                             // seconds that a visitor stays in the shop
const people = 2_000_000, tickets = 60_000, basket = 2.5;
const share = 0.6;                             // 60 percent of those who enter really buy

const buyers = tickets / basket;
const letIn = buyers / share;                  // so many must enter until the tickets are gone
const whole = (n: number) => Math.round(n).toLocaleString("en-US");
for (const inside of [3_000, 9_000]) {         // how many visitors the shop can serve at the same time
  const perSecond = inside / visit;            // Little's law: people inside = arrivals per second x time inside
  console.log(`${whole(inside)} inside: ${perSecond.toFixed(1)} enter each second, sold out after ${Math.round(letIn / perSecond / 60)} minutes`);
}
console.log(`number ${whole(letIn)} in the line is about the last one with a chance`);
console.log(`${whole(people - letIn)} people wait for nothing, so tell them early`);
