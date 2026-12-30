// 1.5 The design interview method
// Program "burst" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node burst.ts (Node.js 22.18 or newer).

// A burst of 20,000 scans a second for one minute meets workers that store fewer. The queue holds the rest.
const normal = 4_000, burstRate = 20_000, burstSeconds = 60;

const show = (n: number, width: number): string => Math.round(n).toLocaleString("en-US").padStart(width);

for (const workers of [4_000, 6_000, 10_000]) {
  const longest = (burstRate - workers) * burstSeconds;       // what flows in and does not flow out
  const spare = workers - normal;                             // what is left to empty the queue afterwards
  const end = spare > 0 ? `empty after ${Math.round(burstSeconds + longest / spare)} s` : "never empty again";
  console.log(`workers store ${show(workers, 6)}/s: up to ${show(longest, 7)} waiting, ` +
    `the last one waits ${show(longest / workers, 3)} s, ${end}`);
}
