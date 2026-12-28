// 8.12 Design an LLM gateway and the path to the GPU
// Program "quota" in TypeScript, from the Brainy Bytes System Design subject.
// It needs real servers: see the setup steps in the chapter. The addresses come from environment variables
// (SD_PG_DSN, SD_PG_URL, SD_PG_JDBC, SD_REDIS_URL, SD_HTTP_PORT), each with a local default.
// Install the packages with npm install redis.
// Run it with node quota.ts (Node.js 22.18 or newer).

// One team may use 30,000 tokens in this minute. Twenty requests arrive at the same moment.
import { createClient } from "redis";

const LIMIT = 30_000, PROMPT = 2_000, MAX = 1_000;                // a prompt has 2,000 tokens, an answer has 1,000 at most
// what the model will really write, nobody knows it yet
const answers = [170, 205, 102, 419, 252, 295, 129, 96, 84, 60, 255, 331, 198, 441, 80, 163, 316, 324, 234, 191];
const LEFT = "left:team-tea", OPEN = "open:team-tea";

const connect = () => createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" }).connect();
const crew = await Promise.all(answers.map(connect));             // one connection for each request
const r = crew[0];

const RESERVE = `
local left = tonumber(redis.call('GET', KEYS[1]))
local need = tonumber(ARGV[2])
if left < need then return 0 end
redis.call('DECRBY', KEYS[1], need)
redis.call('HSET', KEYS[2], ARGV[1], need)                      -- an open loan, with the name of the request
return 1`;
const SETTLE = `
local lent = redis.call('HGET', KEYS[2], ARGV[1])
if not lent then return 0 end                                   -- settled before, so do nothing
redis.call('HDEL', KEYS[2], ARGV[1])
redis.call('INCRBY', KEYS[1], tonumber(lent) - tonumber(ARGV[2]))
return 1`;

async function script(text: string, request: number, tokens: number, connection = r): Promise<boolean> {
  return await connection.eval(text, { keys: [LEFT, OPEN], arguments: [`${request}`, `${tokens}`] }) === 1;
}

const number = async (key: string) => Number(await r.get(key));
const show = (n: number) => n.toLocaleString("en-US");

await r.set("used", 0);
const allowed = await Promise.all(crew.map(async (c) => Number(await c.get("used")) < LIMIT));
// all of them have looked, now the model works, and each one counts when its answer is complete
await Promise.all(crew.map(async (c, n) => {
  if (allowed[n]) await c.incrBy("used", PROMPT + answers[n]);
}));
console.log("look first, count later:  ", show(await number("used")), "tokens used of", show(LIMIT));

await r.set(LEFT, LIMIT);
const passed: number[] = [];
await Promise.all(crew.map(async (c, n) => {
  if (await script(RESERVE, n, PROMPT + MAX, c)) passed.push(n);
}));
console.log("reserve the largest case: ", passed.length, "requests pass,", 20 - passed.length, "are told to wait, left:", await r.get(LEFT));

const cost = passed.map((_, i) => PROMPT + answers[i]);           // the first one that passed gets the first answer
for (const [i, n] of passed.entries()) await script(SETTLE, n, cost[i]);
await script(SETTLE, passed[0], cost[0]);                         // the message comes a second time
const used = cost.reduce((a, b) => a + b, 0), left = await number(LEFT);
console.log("after settling:           ", `used ${show(used)}, left ${show(left)}, together ${show(used + left)}`);

let more = 0;
for (const n of answers.keys()) {
  if (!passed.includes(n) && await script(RESERVE, n, PROMPT + MAX)) more += 1;
}
console.log("now also pass:            ", more, "more, open loans:", await r.hLen(OPEN));
await Promise.all(crew.map((c) => c.close()));
