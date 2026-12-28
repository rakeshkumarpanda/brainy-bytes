//@note The commands of a multi that ends with execAsPipeline go to Redis in one piece and without a transaction, as the pipeline of the Python version does. The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the number of writes differs a little. The mix saves 83 percent of them in place of 84, and the conclusions are the same.
// Three ways to build the same feed, on a real Redis: deliver everything, collect everything, or a mix.
import { isDeepStrictEqual } from "node:util";
import { createClient } from "redis";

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
const random = mulberry32(7);
const USERS = 2000, STAR = 0, PAGE = 20, KEEP = 800;
const anybody = () => 1 + Math.floor(random() * (USERS - 1));       // everybody except the star

function sample(n: number): Set<number> {                           // n different people
  const chosen = new Set<number>();
  while (chosen.size < n) chosen.add(anybody());
  return chosen;
}

const follows = new Map<number, Set<number>>([[STAR, new Set()]]);
for (let u = 1; u < USERS; u++) {
  //@ Everybody follows the star and 20 others.
  const friends = sample(20).add(STAR);
  friends.delete(u);
  follows.set(u, friends);
}
//@ The other direction, which we need for delivery.
const followers: number[][] = Array.from({ length: USERS }, () => []);
for (const [reader, authors] of follows) {
  for (const author of authors) followers[author].push(reader);
}
const posts = Array.from({ length: 400 }, (_, i) => ({ n: i + 1, author: (i + 1) % 20 === 0 ? STAR : anybody() }));

const average = followers.slice(1).reduce((sum, list) => sum + list.length, 0) / (USERS - 1);
console.log(`2,000 people, star has ${followers[STAR].length.toLocaleString("en-US")} followers, the others ${average.toFixed(0)} on average`);
console.log(`${posts.length} posts, ${posts.filter((p) => p.author === STAR).length} of them by star\n`);

/** Save each post in the list of its author. Up to limit followers, put its number into their feeds too. */
async function write(way: string, limit: number): Promise<number> {
  let done = 0;
  const pipe = r.multi();
  for (const { n, author } of posts) {
    const entry = { score: n, value: String(n) };
    pipe.zAdd(`${way}:own:${author}`, entry);
    done += 1;
    if (followers[author].length > limit) continue;
    for (const f of followers[author]) {
      pipe.zAdd(`${way}:feed:${f}`, entry);
      //@ Keep only the newest 800 entries of a feed.
      pipe.zRemRangeByRank(`${way}:feed:${f}`, 0, -KEEP - 1);
      done += 1;
    }
  }
  await pipe.execAsPipeline();
  return done;
}

/** The feed itself, and the lists of all authors who are not delivered. */
async function read(way: string, user: number, limit: number): Promise<{ page: number[]; looks: number }> {
  const keys = limit > 0 ? [`${way}:feed:${user}`] : [];
  for (const author of follows.get(user)!) {
    //@ Whoever was not delivered must be collected.
    if (followers[author].length > limit) keys.push(`${way}:own:${author}`);
  }
  const found = await Promise.all(keys.map((key) => r.zRange(key, 0, PAGE - 1, { REV: true })));
  const page = found.flat().map(Number).sort((a, b) => b - a).slice(0, PAGE);
  return { page, looks: keys.length };
}

const readers = [...sample(300)];
const pages: number[][][] = [];
console.log("way                       writes   lists looked at for one page");
//@ A single number, the limit, turns one way into the other.
for (const [name, way, limit] of [["deliver everything", "push", 1e9], ["collect everything", "pull", 0], ["deliver up to 1,000", "mix", 1000]] as const) {
  const done = await write(way, limit);
  const got = [];
  for (const user of readers) got.push(await read(way, user, limit));
  pages.push(got.map((g) => g.page));
  const looks = got.reduce((sum, g) => sum + g.looks, 0) / got.length;
  console.log(`${name.padEnd(22)} ${done.toLocaleString("en-US").padStart(9)}   ${looks.toFixed(1).padStart(6)}`);
}
const [push, pull, mix] = pages;
console.log("\nall three give every reader the same page:", isDeepStrictEqual(push, pull) && isDeepStrictEqual(pull, mix));
await r.close();
