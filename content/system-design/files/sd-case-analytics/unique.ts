// 8.10 Design ad click counting, top lists, metrics and leaderboards
// Program "unique" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node unique.ts (Node.js 22.18 or newer).

// How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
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
const random = mulberry32(3);
const truth = new Set<string>();
const hours: string[] = [];
let byHour = 0;
for (let hour = 0; hour < 6; hour++) {
  const people = Array.from({ length: 60_000 }, () => `user${Math.floor(random() * 150_000)}`);        // 60,000 views in each hour
  for (const person of people) truth.add(person);
  byHour += new Set(people).size;
  hours.push(`seen:${hour}`);
  for (let i = 0; i < people.length; i += 5_000) {
    await r.pfAdd(hours[hour], people.slice(i, i + 5_000));
    await r.sAdd("exact", people.slice(i, i + 5_000));
  }
}

console.log("views:                    ", 6 * 60_000);
console.log("different people, exact:  ", truth.size);
console.log("the six hours added up:   ", byHour);
const guess = await r.pfCount(hours);
const error = Math.abs(guess - truth.size) / truth.size * 100;
console.log("six sketches put together:", guess, `  error ${error.toFixed(1)}%`);
const kilobytes = async (key: string) => Math.floor((await r.memoryUsage(key, { SAMPLES: 0 }) ?? 0) / 1000);
console.log("one sketch needs", await kilobytes("seen:0"), "KB, the full list", await kilobytes("exact"), "KB");
await r.close();
