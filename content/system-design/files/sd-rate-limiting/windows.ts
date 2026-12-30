// 2.6 Rate limiting and load shedding
// Program "windows" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node windows.ts (Node.js 22.18 or newer).

// The same requests under three rules. The limit is 5 requests per 60 seconds.
const LIMIT = 5, WINDOW = 60;
const arrivals = [50, 52, 54, 56, 58, 61, 63, 65, 67, 69, 112, 118];      // seconds

type Rule = (t: number) => boolean;

function fixed(): Rule {
  const count = new Map<number, number>();              // one number for each minute
  return (t) => {
    const slot = Math.floor(t / WINDOW);                // the number of the current minute
    const now = (count.get(slot) ?? 0) + 1;
    count.set(slot, now);
    return now <= LIMIT;
  };
}

function log(): Rule {
  const times: number[] = [];                           // one time for each request
  return (t) => {
    while (times.length > 0 && times[0] <= t - WINDOW) times.shift();     // forget what is older than 60 seconds
    if (times.length >= LIMIT) return false;
    times.push(t);
    return true;
  };
}

function twoCounters(): Rule {
  const count = new Map<number, number>();
  return (t) => {
    const slot = Math.floor(t / WINDOW), inside = t % WINDOW;
    const share = (WINDOW - inside) / WINDOW;           // how much of the last minute still counts
    const now = count.get(slot) ?? 0;
    const estimate = (count.get(slot - 1) ?? 0) * share + now;
    if (estimate >= LIMIT) return false;
    count.set(slot, now + 1);
    return true;
  };
}

console.log("second       ", arrivals.map((t) => String(t).padStart(3)).join(" "));
for (const [name, rule] of Object.entries({ fixed: fixed(), log: log(), two_counters: twoCounters() })) {
  console.log(name.padEnd(13), arrivals.map((t) => (rule(t) ? "  +" : "  .")).join(" "));
}
