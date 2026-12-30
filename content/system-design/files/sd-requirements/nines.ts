// 1.4 Requirements, availability and scalability
// Program "nines" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node nines.ts (Node.js 22.18 or newer).

// How much downtime does each availability target allow?
function pretty(seconds: number): string {
  if (seconds >= 86_400) return `${(seconds / 86_400).toFixed(1)} days`;
  if (seconds >= 3_600) return `${(seconds / 3_600).toFixed(1)} hours`;
  if (seconds >= 60) return `${(seconds / 60).toFixed(1)} minutes`;
  return `${seconds.toFixed(1)} seconds`;
}

const DAY = 86_400;
const requestsADay = 2_500_000;
console.log("target    per year      per 30 days    failed requests a day");
for (const percent of [99.0, 99.9, 99.99, 99.999]) {
  const bad = 1 - percent / 100;                        // the share that may fail
  const year = pretty(bad * 365 * DAY), month = pretty(bad * 30 * DAY);
  const failed = Math.round(bad * requestsADay).toLocaleString("en-US");
  console.log(`${String(percent).padEnd(7)}   ${year.padEnd(12)}  ${month.padEnd(13)}  ${failed}`);
}
