//@note The full list lies in Redis only to compare the sizes. The exact number is counted in the program with a Set. Node.js has no random generator with a seed, so mulberry32 is written out, a well known small one.
//@varies The random people of TypeScript are others than those of Python, so the numbers differ a little. The usual error of the sketch is below one percent, and in a single run it may be larger or smaller.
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
  //@ The same 150,000 people come again and again.
  const people = Array.from({ length: 60_000 }, () => `user${Math.floor(random() * 150_000)}`);        // 60,000 views in each hour
  for (const person of people) truth.add(person);
  byHour += new Set(people).size;
  hours.push(`seen:${hour}`);
  for (let i = 0; i < people.length; i += 5_000) {
    //@ The sketch of this hour.
    await r.pfAdd(hours[hour], people.slice(i, i + 5_000));
    //@ The full list, only to check.
    await r.sAdd("exact", people.slice(i, i + 5_000));
  }
}

console.log("views:                    ", 6 * 60_000);
console.log("different people, exact:  ", truth.size);
console.log("the six hours added up:   ", byHour);
//@ Six sketches are joined, and people who came in several hours count once.
const guess = await r.pfCount(hours);
const error = Math.abs(guess - truth.size) / truth.size * 100;
console.log("six sketches put together:", guess, `  error ${error.toFixed(1)}%`);
const kilobytes = async (key: string) => Math.floor((await r.memoryUsage(key, { SAMPLES: 0 }) ?? 0) / 1000);
console.log("one sketch needs", await kilobytes("seen:0"), "KB, the full list", await kilobytes("exact"), "KB");
await r.close();
