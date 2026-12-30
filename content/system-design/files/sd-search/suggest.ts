// 2.7 Search and typeahead
// Program "suggest" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node suggest.ts (Node.js 22.18 or newer).

// Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const searches = { team: 95, tea: 90, teacher: 80, toy: 70, teapot: 60, ten: 40, table: 85, teal: 5 };

await r.zAdd("words", Object.keys(searches).map((value) => ({ value, score: 0 })));     // equal scores, so sorted by name
console.log("by name  tea:", await r.zRange("words", "[tea", "[tea\xff", { BY: "LEX" }));

const TOP = 5;
const beginnings = (word: string): string[] => [...word].map((_, i) => "top:" + word.slice(0, i + 1));

for (const [word, count] of Object.entries(searches)) {
  for (const key of beginnings(word)) {
    await r.zAdd(key, { value: word, score: count });
    await r.zRemRangeByRank(key, 0, -TOP - 1);          // keep only the best five
  }
}
console.log("by count te :", await r.zRange("top:te", 0, 2, { REV: true }));
console.log("by count tea:", await r.zRange("top:tea", 0, 2, { REV: true }));

async function searched(word: string, times: number): Promise<void> {
  for (const key of beginnings(word)) {
    await r.zIncrBy(key, times, word);
    await r.zRemRangeByRank(key, 0, -TOP - 1);
  }
}

await searched("teapot", 100);                          // a teapot is in the news today
const later = await r.zRangeWithScores("top:te", 0, 2, { REV: true });
console.log("a day later :", later.map(({ value, score }) => [value, score]));
console.log("in top:t     :", await r.zScore("top:t", "teapot"));
console.log("keys for prefixes:", (await r.keys("top:*")).length);
await r.close();
