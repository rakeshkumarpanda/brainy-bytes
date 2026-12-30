//@note Math.random cannot start from a seed, so the small generator mulberry32 stands at the top. A rule is a function that gets a minute and says true or false.
//@varies The random numbers are others than those of Python, so the sixty hiccups lie at other minutes. The seed is chosen so that the counts are the same as in the text.
// Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
const MINUTES = 30 * 24 * 60, PER_MINUTE = 1000, BUDGET = 0.001;

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(7);
const rate: number[] = Array(MINUTES).fill(0.0002);               // the usual share of failures
//@ Toast: short, harmless and frequent.
for (let i = 0; i < 60; i++) {                                    // sixty short hiccups that heal by themselves
  rate[Math.floor(random() * MINUTES)] = 0.03;
}
//@ Start, length in minutes and share of failures.
const troubles = [
  { name: "outage", start: 10_000, length: 10, share: 1.0 },
  { name: "bad release", start: 20_000, length: 90, share: 0.02 },
  { name: "slow leak", start: 30_000, length: 4000, share: 0.0025 },
];
for (const { start, length, share } of troubles) rate.fill(share, start, start + length);

const total = [0];
for (const r of rate) total.push(total.at(-1)! + r * PER_MINUTE);
const spent = total.at(-1)! / (MINUTES * PER_MINUTE * BUDGET);
console.log(`budget used in the month: ${(100 * spent).toFixed(0)}%`);

//@ With a running total, each window is one subtraction.
function burn(minute: number, window: number): number {           // how many times too fast, over the last window
  const from = Math.max(0, minute + 1 - window);
  return (total[minute + 1] - total[from]) / (window * PER_MINUTE) / BUDGET;
}

//@ The rule of the two people at the bathtub.
function pair(minute: number, long: number, short: number, limit: number): boolean {     // both windows must agree
  return burn(minute, long) >= limit && burn(minute, short) >= limit;
}

const rules: Record<string, (minute: number) => boolean> = {
  "5 min over the goal": m => burn(m, 5) >= 1,
  "36 h over the goal ": m => burn(m, 36 * 60) >= 1,
  "1 h at 14.4        ": m => burn(m, 60) >= 14.4,
  //@ The first two rows of the table in the Workbook.
  "two pairs that page": m => pair(m, 60, 5, 14.4) || pair(m, 360, 30, 6),
  //@ The third row, which writes a ticket.
  "3 day pair, ticket ": m => pair(m, 4320, 360, 1),
};
console.log("rule                 alarms  false   " + troubles.map(t => t.name.padStart(17)).join("   "));
for (const [name, rule] of Object.entries(rules)) {
  const alarms: { start: number; end: number }[] = [];
  let on = false;
  for (let m = 0; m < MINUTES; m++) {
    const now = rule(m);
    if (now && !on) alarms.push({ start: m, end: MINUTES });
    if (on && !now) alarms.at(-1)!.end = m;
    on = now;
  }
  const real = new Set<number>();
  const cells = troubles.map(({ start, length }) => {
    for (const a of alarms) if (start <= a.start && a.start < start + length + 60) real.add(a.start);
    const hit = alarms.find(a => start <= a.start && a.start < start + length);
    if (!hit) return "missed";
    const quiet = Math.max(0, hit.end - start - length);
    return `${String(hit.start - start + 1).padStart(4)} min, +${String(quiet).padStart(4)}`;
  });
  const counts = `${String(alarms.length).padStart(5)}  ${String(alarms.length - real.size).padStart(5)}`;
  console.log(`${name}  ${counts}   ${cells.map(c => c.padStart(17)).join("   ")}`);
}
