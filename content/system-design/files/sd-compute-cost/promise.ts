// 7.7 Compute, autoscaling and cost
// Program "promise" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node promise.ts (Node.js 22.18 or newer).

// How many machines should we promise to pay for during a whole year?
// m7i.large, Linux, N. Virginia, read on 25 December 2026: price per hour without and with a promise of one year.
const FULL = 0.1008, PROMISED = 0.06668;
const need = [4, 3, 3, 5, 8, 10, 12, 12, 11, 9, 7, 5];     // machines in use, for each two hours of a day

const sum = (numbers: number[]): number => numbers.reduce((a, b) => a + b, 0);
const percent = (share: number): string => `${(100 * share).toFixed(0)}%`;

function day(promise: number): number {
  const extra = sum(need.map(n => Math.max(0, n - promise)));      // rented when needed
  return 2 * (12 * promise * PROMISED + extra * FULL);
}

console.log(`a promised machine must work more than ${percent(PROMISED / FULL)} of the time`);
let best = 0;
for (let k = 1; k < 13; k++) if (day(k) < day(best)) best = k;
for (const k of [0, 3, 5, 7, 9, 12]) {
  const busy = need.filter(n => n >= k).length / 12;
  console.log(`promise ${String(k).padStart(2)}: ${day(k).toFixed(2).padStart(6)} per day, `
    + `machine number ${k} works ${percent(busy)} of the time`);
}
console.log(`best: ${best} machines, ${percent(1 - day(best) / day(0))} saved`);
