// 7.2 SLOs, incidents and postmortems
// Program "burnmath" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node burnmath.ts (Node.js 22.18 or newer).

// Where 14.4 comes from, and how long each rule needs. All times are in hours.
const MONTH = 30 * 24;
const budget = 0.001;                                // the goal is 99.9 percent

const percent = (x: number, digits: number): string => `${(100 * x).toFixed(digits)}%`;
const fixed = (x: number, digits: number, width: number): string => x.toFixed(digits).padStart(width);

const rules = [
  { kind: "page", window: 1, share: 0.02 },          // share: how much of the budget may be used in this window
  { kind: "page", window: 6, share: 0.05 },
  { kind: "ticket", window: 72, share: 0.10 },
];
const rates = rules.map(rule => ({ ...rule, rate: rule.share * MONTH / rule.window }));
for (const { kind, window, share, rate } of rates) {
  console.log(`${kind.padEnd(6)} ${percent(share, 0).padStart(4)} of the budget in ${String(window).padStart(2)} h: `
    + `burn rate ${fixed(rate, 1, 4)}, error rate ${percent(rate * budget, 2)}`);
}

console.log("errors   burn   empty after   first alarm");
for (const errors of [1.0, 0.1, 0.02, 0.01, 0.003, 0.0005]) {
  const burn = errors / budget;
  const empty = MONTH / burn;
  const alarms = rates.filter(r => burn >= r.rate).map(r => ({ kind: r.kind, after: r.window * r.rate / burn }));
  const first = alarms.sort((a, b) => a.after - b.after)[0];
  const alarm = first ? `${first.kind} after ${fixed(first.after * 60, 1, 6)} min` : "never, and that is right";
  console.log(`${percent(errors, 2).padStart(6)}  ${fixed(burn, 1, 5)}   ${fixed(empty, 1, 7)} h    ${alarm}`);
}
