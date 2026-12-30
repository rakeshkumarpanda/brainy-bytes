// 3.2 Choosing a data model
// Program "basket" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node basket.ts (Node.js 22.18 or newer).

// Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();

// 1. A session: one key, one value, and a time to live
await r.set("session:ab12", JSON.stringify({ user: 7, name: "Asha" }), { expiration: { type: "PX", value: 300 } });
console.log("session now:       ", await r.get("session:ab12"));
await sleep(400);
console.log("after 0.4 seconds: ", await r.get("session:ab12"));

// 2. A basket: a hash, so that one item can change without rewriting the others
await r.hSet("basket:7", { "book:10": 1, "book:11": 2 });
await r.hIncrBy("basket:7", "book:10", 1);
console.log("basket of user 7:  ", { ...(await r.hGetAll("basket:7")) });

// 3. Best sellers: a sorted set keeps its members in order of their score
const sales: [string, number][] = [["Dune", 41], ["Emma", 17], ["The Hobbit", 63], ["Dune", 5]];
for (const [book, sold] of sales) {
  await r.zIncrBy("sold:2026-12", sold, book);
}
const top = await r.zRangeWithScores("sold:2026-12", 0, 1, { REV: true });
console.log("top two:           ", top.map(({ value, score }) => [value, score]));

// 4. The question that this model cannot answer directly
for (let u = 100; u < 1100; u++) await r.hSet(`basket:${u}`, `book:${u % 40}`, 1);
let asked = 0, found = 0;
for await (const keys of r.scanIterator({ MATCH: "basket:*", COUNT: 500 })) {
  for (const key of keys) {
    asked += 1;
    if (await r.hExists(key, "book:10")) found += 1;
  }
}
console.log(`who has book 10 in the basket? looked into ${asked.toLocaleString("en-US")} baskets to find ${found}`);
await r.close();
