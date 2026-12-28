//@note The client is the package redis. Every command of Redis is a method in camel case, for example HINCRBY is hIncrBy. A key that is gone gives null.
// Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();

// 1. A session: one key, one value, and a time to live
//@ PX sets the time to live in milliseconds. After that Redis removes the key by itself.
await r.set("session:ab12", JSON.stringify({ user: 7, name: "Asha" }), { expiration: { type: "PX", value: 300 } });
console.log("session now:       ", await r.get("session:ab12"));
//@ Wait until the time is over, then ask again.
await sleep(400);
console.log("after 0.4 seconds: ", await r.get("session:ab12"));

// 2. A basket: a hash, so that one item can change without rewriting the others
//@ A hash holds several fields under one key.
await r.hSet("basket:7", { "book:10": 1, "book:11": 2 });
//@ Only this field changes, and Redis does it in one step, so two clicks cannot get in each other's way.
await r.hIncrBy("basket:7", "book:10", 1);
console.log("basket of user 7:  ", { ...(await r.hGetAll("basket:7")) });

// 3. Best sellers: a sorted set keeps its members in order of their score
const sales: [string, number][] = [["Dune", 41], ["Emma", 17], ["The Hobbit", 63], ["Dune", 5]];
for (const [book, sold] of sales) {
  //@ Add to the score of a member. The set stays sorted all the time.
  await r.zIncrBy("sold:2026-12", sold, book);
}
const top = await r.zRangeWithScores("sold:2026-12", 0, 1, { REV: true });
console.log("top two:           ", top.map(({ value, score }) => [value, score]));

// 4. The question that this model cannot answer directly
for (let u = 100; u < 1100; u++) await r.hSet(`basket:${u}`, `book:${u % 40}`, 1);
let asked = 0, found = 0;
//@ Walk through all keys that begin with basket, in portions.
for await (const keys of r.scanIterator({ MATCH: "basket:*", COUNT: 500 })) {
  for (const key of keys) {
    asked += 1;
    if (await r.hExists(key, "book:10")) found += 1;
  }
}
console.log(`who has book 10 in the basket? looked into ${asked.toLocaleString("en-US")} baskets to find ${found}`);
await r.close();
