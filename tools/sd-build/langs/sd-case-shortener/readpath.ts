//@note The bits of the Bloom filter lie in a Uint8Array. The package pg has no COPY, so the 5,000 links travel as one array, and unnest turns it into rows. The function mulberry32 is a small random generator with a seed, because Math.random cannot start from a seed.
//@varies The random numbers of TypeScript are others than those of Python, so the counts differ a little and the conclusions are the same.
// The read path on a real Postgres and a real Redis: how many questions reach the database?
import { createHash } from "node:crypto";
import pg from "pg";
import { createClient } from "redis";

const db = new pg.Client(process.env.SD_PG_URL ?? "postgres://postgres@127.0.0.1:5432/postgres");
await db.connect();
const cache = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await cache.connect();

// A random generator with a seed: the same seed gives the same numbers in every run.
function mulberry32(seed: number): () => number {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}
const random = mulberry32(4);
const LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ";
const randomCode = () => Array.from({ length: 7 }, () => LETTERS[Math.floor(random() * 62)]).join("");

const codes = [...new Set(Array.from({ length: 5000 }, randomCode))];
await db.query("CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)");
await db.query("INSERT INTO link SELECT code, 'https://example.com/' || code FROM unnest($1::text[]) AS code", [codes]);

//@ Ten bits for each link, as in the chapter on counting and checking at scale.
const BITS = 10 * codes.length;                      // a Bloom filter: ten bits for each link, seven marks
const bloom = new Uint8Array(Math.ceil(BITS / 8));

function places(code: string): number[] {
  const hash = createHash("sha256").update(code).digest();
  return Array.from({ length: 7 }, (_, i) => hash.readUInt32BE(i * 4) % BITS);
}

for (const code of codes) {
  for (const p of places(code)) bloom[p >> 3] |= 1 << (p & 7);
}
const mayExist = (code: string) => places(code).every((p) => (bloom[p >> 3] >> (p & 7)) & 1);

let asked = 0;

async function find(code: string): Promise<string | null> {
  asked += 1;
  const found = await db.query<{ target: string }>("SELECT target FROM link WHERE code = $1", [code]);
  return found.rows[0]?.target ?? null;
}

async function resolve(code: string, useBloom: boolean): Promise<string | null> {
  if (useBloom && !mayExist(code)) return null;      // surely never given out
  const known = await cache.get("l:" + code);
  //@ We stored an empty text for a code that does not exist.
  if (known !== null) return known || null;          // an empty text means: we know that it does not exist
  const target = await find(code);
  //@ Real links stay for an hour, the answer no only for 30 seconds, because the code may be given out soon.
  await cache.set("l:" + code, target ?? "", { expiration: { type: "EX", value: target ? 3600 : 30 } });
  return target;
}

async function play(name: string, clicks: string[], useBloom = false): Promise<void> {
  asked = 0;
  for (const code of clicks) await resolve(code, useBloom);
  const count = clicks.length.toLocaleString("en-US").padStart(6);
  console.log(`${name.padEnd(44)} ${count} clicks, ${asked.toLocaleString("en-US").padStart(5)} questions to Postgres`);
}

//@ The link on place 1 is clicked twice as often as place 2 and ten times as often as place 10.
let sum = 0;
const upTo = codes.map((_, i) => (sum += 1 / (i + 1)));          // the weights 1, 1/2, 1/3 and so on, added up
function popularCode(): string {
  const x = random() * sum;
  return codes[upTo.findIndex((edge) => x < edge)];              // the first edge above x belongs to the chosen link
}

const people = Array.from({ length: 30000 }, popularCode);
const top = new Set(codes.slice(0, 50));
const share = people.filter((code) => top.has(code)).length / people.length;
console.log(`the 50 most popular of 5,000 links get ${(share * 100).toFixed(0)}% of the clicks`);
await play("people, cache empty at the start", people);
await play("the same people again, cache warm", people);
await play("a robot repeats one code that does not exist", Array(3000).fill("AAAAAAA"));
const robot = Array.from({ length: 3000 }, randomCode);
await play("a robot tries 3,000 different codes", robot);
await cache.flushDb();
await play("the same robot, with a Bloom filter in front", robot, true);

await db.end();
await cache.close();
