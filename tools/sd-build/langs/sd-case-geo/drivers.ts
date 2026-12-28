//@note The commands of a multi that ends with exec go to Redis together and are done as one step. With execAsPipeline they go together and without the transaction. The function mulberry32 is a small random generator with a seed.
//@varies The random places of TypeScript are others than those of Python, so the other drivers have other names and distances. The Node.js client is faster than the one of Python, so it writes more than 100,000 positions per second. The plan with several servers stays, because the searches need time too and no server should run at its limit.
// Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
import { createClient, GEO_REPLY_WITH } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}
const random = mulberry32(3);
const uniform = (low: number, high: number) => low + random() * (high - low);
const NOW = 1_800_000_000;                                    // we play with our own clock, in seconds

async function report(driver: string, longitude: number, latitude: number, at: number): Promise<void> {
  await r.multi()
    //@ A new position replaces the old one. The set does not grow.
    .geoAdd("pos:blr", { longitude, latitude, member: driver })        // where the driver is, the old place is overwritten
    //@ The time of the last report, in its own sorted set.
    .zAdd("seen:blr", { score: at, value: driver })                    // when we heard of the driver last
    .exec();
}

async function nearest(count: number): Promise<string[]> {
  const here = { longitude: 77.6050, latitude: 12.9712 };
  //@ The boxes around the point are searched, then the distances are measured.
  const found = await r.geoSearchWith("pos:blr", here, { radius: 2, unit: "km" }, [GEO_REPLY_WITH.DISTANCE], { SORT: "ASC", COUNT: count });
  return found.map((d) => `${d.member} ${(Number(d.distance) * 1000).toFixed(0)} m`);
}

async function sweep(now: number, silence = 30): Promise<number> {
  //@ All drivers whose last report is older than the limit.
  const quiet = await r.zRange("seen:blr", "-inf", now - silence, { BY: "SCORE" });
  if (quiet.length > 0) {
    await r.zRem("pos:blr", quiet);
    await r.zRem("seen:blr", quiet);
  }
  return quiet.length;
}

for (let i = 0; i < 5000; i++) {
  await report(`d${i}`, uniform(77.45, 77.75), uniform(12.85, 13.10), NOW - Math.floor(random() * 5));
}
//@ The phone with the empty battery.
await report("ghost", 77.6051, 12.9712, NOW - 600);           // this phone fell silent ten minutes ago

console.log("drivers known:", await r.zCard("pos:blr"));
const [text] = await r.geoHash("pos:blr", "ghost");
console.log("one position is one number:", await r.zScore("pos:blr", "ghost"), "and as text", text);
console.log("before the sweep:", await nearest(3));
console.log("swept away:", await sweep(NOW));
console.log("after the sweep: ", await nearest(3));

await report("d42", 77.6052, 12.9713, NOW + 4);               // driver 42 moves next to us
console.log("d42 has moved:   ", await nearest(1), "known:", await r.zCard("pos:blr"));

const start = performance.now();
for (let group = 0; group < 200; group++) {
  const pipe = r.multi();
  for (let i = 0; i < 500; i++) {
    pipe.geoAdd("pos:blr", { longitude: uniform(77.45, 77.75), latitude: 12.97, member: `d${(group * 500 + i) % 5000}` });
  }
  //@ Many small commands in one packet, so that the network is not the limit.
  await pipe.execAsPipeline();
}
const perSecond = 100_000 / ((performance.now() - start) / 1000);
console.log(`positions written per second by one client, in groups of 500: about ${(Math.round(perSecond / 10_000) * 10_000).toLocaleString("en-US")}`);
await r.close();
