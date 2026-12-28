// 7.3 Changing code and settings safely
// Program "harm" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node harm.ts (Node.js 22.18 or newer).

// How many bad answers does one faulty release cause? Only three numbers matter.
const perSecond = 1000;           // requests of the whole shop
const broken = 0.10;              // the fault hits one request in ten

function bad(share: number, minutes: number): string {
  const answers = Math.round(perSecond * 60 * minutes * share * broken);
  return answers.toLocaleString("en-US").padStart(9);
}

console.log("everybody at once, noticed and undone in 30 min:", bad(1.00, 30));
console.log("everybody at once, noticed and undone in 5 min :", bad(1.00, 5));
console.log("5 percent first,   noticed and undone in 30 min:", bad(0.05, 30));
console.log("5 percent first,   noticed and undone in 5 min :", bad(0.05, 5));

console.log("changes  chance that all are fine  pairs that may be the reason");
for (const changes of [1, 3, 10, 30]) {
  const fine = 0.98 ** changes;                       // we assume that 2 percent of all changes are faulty
  const pairs = changes * (changes - 1) / 2;
  const percent = `${(100 * fine).toFixed(0)}%`;
  console.log(`${String(changes).padStart(7)}  ${percent.padStart(24)}  ${String(pairs).padStart(28)}`);
}
