//@note Redis runs the script, not Node, so the script is the same text in every language. The function scriptLoad sends it once, and evalSha then sends only its short fingerprint.
// A token bucket that all app servers share. The whole decision runs inside Redis.
import { setTimeout as sleep } from "node:timers/promises";
import { createClient } from "redis";

const URL = process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0";
const TAKE = `
//@ ARGV holds the values. They arrive as text, so they are turned into numbers.
local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
//@ The time comes from Redis, so the clocks of the app servers do not matter.
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
//@ The two stored numbers: the tokens and the time of the last look.
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
//@ A new customer has no key yet and starts with a full bucket.
local tokens = tonumber(b[1]) or size
local at = tonumber(b[2]) or now
//@ The lazy refill from the last lesson.
tokens = math.min(size, tokens + (now - at) * rate / 1000)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  //@ How long until one whole token is there.
  wait = math.ceil((1 - tokens) * 1000 / rate)
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
//@ After this time the bucket would be full anyway, so the key may go.
redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
return {wait == 0 and 1 or 0, math.floor(tokens), wait}
`;

type Answer = { ok: boolean; left: number; waitMs: number };

async function appServer() {
  const redis = createClient({ url: URL });
  await redis.connect();
  //@ The client sends the script once and then only its short fingerprint.
  const take = await redis.scriptLoad(TAKE);

  async function ask(customer: string, size = 20, rate = 10): Promise<Answer> {
    //@ The name of the customer in braces, for a Redis cluster.
    const key = `limit:{${customer}}`;
    const answer = await redis.evalSha(take, { keys: [key], arguments: [String(size), String(rate)] });
    const [ok, left, waitMs] = answer as number[];
    return { ok: ok === 1, left, waitMs };
  }
  return { redis, ask };
}

const servers = [await appServer(), await appServer(), await appServer()];

// n requests of one customer, spread over the three servers, all at once
async function rush(n: number): Promise<number> {
  const answers = await Promise.all(Array.from({ length: n }, (_, i) => servers[i % 3].ask("asha")));
  return answers.filter((answer) => answer.ok).length;
}

console.log("a rush of 60 requests: allowed", await rush(60));
console.log("one more:", (await servers[0].ask("asha")).ok ? "allowed" : "refused with a waiting time");
console.log("another customer: allowed, tokens left", (await servers[1].ask("ben")).left);
await sleep(1020);
console.log("a second later, 60 again: allowed", await rush(60));
const keys = (await servers[0].redis.keys("*")).sort();
console.log("keys in Redis:", keys, " life of the key at most", 1000 * 20 / 10, "ms");
const start = performance.now();
for (let i = 0; i < 2000; i++) await servers[0].ask(`user${i % 100}`, 1000, 1000);
console.log("one decision takes less than a millisecond:", (performance.now() - start) / 2000 < 1);
for (const server of servers) await server.redis.close();
