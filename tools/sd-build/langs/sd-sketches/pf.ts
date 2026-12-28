//@note The client is the package redis. A command with many names takes a whole array.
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
    //@ PFADD adds names to the sketch. It returns 1 if a register has changed.
    await r.pfAdd(`day:${day}`, some);
    //@ For comparison an exact set.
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
//@ The wrong way: people who come on two days are counted twice.
for (const d of week) sum += await r.pfCount(d);
console.log("sum of the seven days", sum, " which counts people twice");
//@ With several keys Redis merges them for the answer.
console.log("the week exactly", truth, " by the sketches", await r.pfCount(week));
//@ And this keeps the merged sketch.
await r.pfMerge("week", week);
console.log("one merged sketch for the week:", await r.pfCount("week"), "in", await r.strLen("week"), "bytes");
console.log("does adding an old visitor change anything:", (await r.pfAdd("day:0", "user:1")) === 1);

await r.close();
