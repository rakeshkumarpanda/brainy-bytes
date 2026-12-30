//@note The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed. The range(300) of the lesson text is people(300) here.
//@varies The random numbers of TypeScript are others than those of Python, so a hit rate can differ by a few percent and the conclusion is the same. The error text begins with OOM, the code that Redis sends in front of the message.
// The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
// 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
import { createClient, ErrorReply } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
const VALUE = "x".repeat(1000);                            // each product page is 1,000 bytes

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): (below: number) => number {
  return below => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return Math.floor((((t ^ (t >>> 14)) >>> 0) / 2 ** 32) * below);
  };
}

async function info(section: string, field: string): Promise<number> {
  const text = await r.info(section);
  return Number(text.match(new RegExp(`^${field}:(\\d+)`, "m"))?.[1]);
}

async function read(key: string): Promise<boolean> {
  if ((await r.get(key)) !== null) return true;
  //@ A miss stores the page. If memory is full, Redis evicts something by itself.
  await r.set(key, VALUE, { expiration: { type: "EX", value: 3600 } });
  return false;
}

async function oneDay(policy: string): Promise<[number, number, number]> {
  const people = mulberry32(1);
  await r.flushAll();
  await r.configSet("maxmemory", "0");
  await r.configSet("maxmemory-policy", policy);
  //@ The limit: what Redis uses now plus 700,000 bytes. This is room for a few hundred pages.
  await r.configSet("maxmemory", String((await info("memory", "used_memory")) + 700_000));
  //@ The morning: only people. The popular pages fill the cache and collect reads.
  for (let i = 0; i < 6000; i++) await read(`popular:${people(300)}`);
  const before = await info("stats", "evicted_keys");
  let hits = 0;
  for (let i = 0; i < 6000; i++) {
    //@ The robot arrives and people go on. Between two people there is always one page of the robot.
    await read(`robot:${i}`);
    if (await read(`popular:${people(300)}`)) hits += 1;
  }
  const evicted = (await info("stats", "evicted_keys")) - before;
  return [hits / 6000, await r.dbSize(), evicted];
}

const roundTo = (n: number, step: number) => Math.round(n / step) * step;

for (const policy of ["allkeys-lru", "allkeys-lfu", "allkeys-random"]) {
  const [rate, keys, evicted] = await oneDay(policy);
  const percent = `${Math.round(rate * 100)}%`.padStart(4);
  console.log(`${policy.padEnd(15)} hit rate of people ${percent}   keys in memory about ${roundTo(keys, 100)}, evicted about ${roundTo(evicted, 1000)}`);
}

await r.configSet("maxmemory-policy", "allkeys-lfu");
await r.configSet("maxmemory", "0");
await r.flushAll();
await r.set("quiet", "some text");
await r.set("busy", "some text");
for (let i = 0; i < 1000; i++) await r.get("busy");
//@ Redis shows the small counter of a key when an LFU policy is active.
const quiet = await r.objectFreq("quiet"), busy = await r.objectFreq("busy");
console.log("LFU counter after 0 reads:", quiet, "and after 1,000 reads: about", roundTo(busy ?? 0, 10));

await r.configSet("maxmemory-policy", "noeviction");
await r.configSet("maxmemory", String((await info("memory", "used_memory")) + 50_000));
try {
  //@ With noeviction a full Redis refuses writes.
  for (let i = 0; i < 1000; i++) await r.set(`fill:${i}`, VALUE);
} catch (e) {
  if (!(e instanceof ErrorReply)) throw e;
  console.log("noeviction:", e.message);
}
//@ Always reset such settings, other programs use the same server.
await r.configSet("maxmemory", "0");
await r.flushAll();
await r.close();
