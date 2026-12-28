// 2.2 Caching patterns and failures
// Program "xfetch" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Run it with node xfetch.ts (Node.js 22.18 or newer).

// Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const random = mulberry32(4);
const delta = 0.5;
const perSecond = 100;           // readers per second

function firstRenewal(beta: number): number {
  let t = -10;                   // seconds before the expiry at 0
  while (t < 0) {
    if (t - delta * beta * Math.log(random()) >= 0) return -t;
    t += 1 / perSecond;
  }
  return 0;
}

for (const beta of [0.5, 1, 2]) {
  const early = Array.from({ length: 500 }, () => firstRenewal(beta));
  const late = early.filter(e => e < delta).length / early.length;
  const average = early.reduce((sum, e) => sum + e, 0) / early.length;
  console.log(`beta ${beta}: first renewal ${average.toFixed(1)} s before the end on average, too late in ${Math.round(late * 100)}% of the cases`);
}
