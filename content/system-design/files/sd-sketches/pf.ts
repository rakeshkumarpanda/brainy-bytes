// 3.8 Sketches: Bloom, count-min and HyperLogLog
// Program "pf" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node pf.ts (Node.js 22.18 or newer).

import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();

/** 40,000 visitors each day, and half of them come back the next day. */
function visitors(day: number): string[] {
  return Array.from({ length: 40_000 }, (_, i) => `user:${day * 20_000 + i}`);
}

for (let day = 0; day < 7; day++) {
  const people = visitors(day);
  for (let i = 0; i < people.length; i += 1000) {
    const some = people.slice(i, i + 1000);
    await r.pfAdd(`day:${day}`, some);
    await r.sAdd(`exact:${day}`, some);
  }
}

const days = [0, 1, 2, 3, 4, 5, 6];
const week = days.map(d => `day:${d}`);
const exact = await r.sCard("exact:0");
console.log("monday exactly", exact, " by the sketch", await r.pfCount("day:0"));
const bytes = (await r.memoryUsage("exact:0", { SAMPLES: 0 })) ?? 0;
console.log("bytes of the set above 1 million:", bytes > 1_000_000, " bytes of the sketch", await r.strLen("day:0"));

const truth = (await r.sUnion(days.map(d => `exact:${d}`))).length;
let sum = 0;
for (const d of week) sum += await r.pfCount(d);
console.log("sum of the seven days", sum, " which counts people twice");
console.log("the week exactly", truth, " by the sketches", await r.pfCount(week));
await r.pfMerge("week", week);
console.log("one merged sketch for the week:", await r.pfCount("week"), "in", await r.strLen("week"), "bytes");
console.log("does adding an old visitor change anything:", (await r.pfAdd("day:0", "user:1")) === 1);

await r.close();
