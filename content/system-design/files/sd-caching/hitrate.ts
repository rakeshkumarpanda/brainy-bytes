// 2.2 Caching patterns and failures
// Program "hitrate" in TypeScript, from the Brainy Bytes System Design subject.
// Run it with node hitrate.ts (Node.js 22.18 or newer).

// What a hit rate means for the user and for the database.
const requests: number = 10_000;            // reads per second
const cacheMs = 1, dbMs = 20;       // one look in the cache, one query

console.log("hit rate   average time   queries per second at the database");
for (const hit of [0, 50, 80, 90, 95, 99]) {
  const miss = 100 - hit;
  const average = cacheMs + dbMs * miss / 100;            // everybody pays the look, only misses pay the query
  const queries = Math.floor(requests * miss / 100);
  const ms = average.toFixed(1).padStart(5);
  const perSecond = queries.toLocaleString("en-US").padStart(6);
  console.log(`${String(hit).padStart(4)}%      ${ms} ms       ${perSecond}`);
}
