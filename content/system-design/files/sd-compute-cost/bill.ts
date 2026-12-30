// 7.7 Compute, autoscaling and cost
// Program "bill" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node bill.ts (Node.js 22.18 or newer).

// The same work for one month, once as a function and once as containers.
// Prices of AWS for N. Virginia, read on 25 December 2026, in dollars. The free amounts are left out.
const GB_SECOND = 0.0000166667;                       // function: one GB of memory for one second
const PER_REQUEST = 0.20 / 1_000_000;                 // function: every request
const CORE_HOUR = 0.04048, GB_HOUR = 0.004445;        // container: one core, one GB, for one hour
const HOURS = 730;                                    // an average month

function functionCost(rate: number, seconds: number, gb: number): number {
  const requests = rate * 3600 * HOURS;
  return requests * (seconds * gb * GB_SECOND + PER_REQUEST);
}

function containers(rate: number, seconds: number, atOnce: number): { count: number; cost: number } {
  const busy = rate * seconds;                        // Little's law: requests in work at the same moment
  const count = Math.max(2, Math.ceil(busy / atOnce));
  return { count, cost: count * (1 * CORE_HOUR + 2 * GB_HOUR) * HOURS };
}

for (const rate of [0.1, 1, 10, 15, 100]) {
  const f = functionCost(rate, 0.1, 1);
  const { count, cost } = containers(rate, 0.1, 20);
  console.log(`${String(rate).padStart(5)} per second: function ${f.toFixed(2).padStart(7)}, `
    + `${count} containers ${cost.toFixed(2).padStart(6)}, cheaper: ${f < cost ? "function" : "containers"}`);
}

const alwaysBusy = 2 * GB_SECOND * 3600 * HOURS;      // a function with 2 GB that never rests
const one = containers(0, 0, 1).cost / 2;
console.log(`2 GB, busy all month: function ${alwaysBusy.toFixed(2)}, one container ${one.toFixed(2)}`);
console.log(`equal when the function is busy ${(100 * one / alwaysBusy).toFixed(0)}% of the time`);
