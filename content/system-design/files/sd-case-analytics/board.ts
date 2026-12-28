// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "board" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node board.ts (Node.js 22.18 or newer).

// A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
import { createClient } from "redis";

function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const random = mulberry32(11);
const players = Array.from({ length: 200_000 }, (_, n) => ({ value: `p${String(n).padStart(6, "0")}`, score: Math.floor(random() * 1_000_000) }));
for (let i = 0; i < players.length; i += 10_000) await r.zAdd("board", players.slice(i, i + 10_000));

const text = (n: number) => n.toLocaleString("en-US");
const show = (list: { value: string; score: number }[]) => list.map((p) => `(${p.value}, ${p.score})`).join(", ");

console.log(`top three: [${show(await r.zRangeWithScores("board", 0, 2, { REV: true }))}]`);
const me = players[123_456];
const place = (await r.zRevRank("board", me.value))!;
console.log(`${me.value} has ${text(me.score)} points and place ${text(place + 1)}`);
const better = players.filter((p) => p.score > me.score || (p.score === me.score && p.value > me.value));
console.log("counted by hand:", 1 + better.length);
console.log(`around me: [${show(await r.zRangeWithScores("board", place - 1, place + 1, { REV: true }))}]`);
await r.zIncrBy("board", 5_000, me.value);
console.log("after 5,000 more points: place", text((await r.zRevRank("board", me.value))! + 1));

// Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
const END = 2_000_000_000;                                     // some second far in the future
for (const [value, points, second] of [["adam", 500, 1_800_000_000], ["zoe", 500, 1_800_000_060]] as const) {
  await r.zAdd("plain", { value, score: points });
  await r.zAdd("fair", { value, score: points * 2 ** 31 + (END - second) });         // earlier means a larger rest
}
console.log("equal points, plain:", await r.zRange("plain", 0, -1, { REV: true }), "  with the time:", await r.zRange("fair", 0, -1, { REV: true }));
const points = Math.floor((await r.zScore("fair", "adam"))! / 2 ** 31);
console.log("points of adam:", points, `  exact up to ${text(2 ** 53 / 2 ** 31)} points`);
await r.close();
