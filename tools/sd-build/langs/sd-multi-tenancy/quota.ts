//@note The library loads each script once with scriptLoad and then calls it by its fingerprint. All arguments of a script are texts.
// Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
import { createClient } from "redis";

const r = createClient({ url: process.env.SD_REDIS_URL ?? "redis://127.0.0.1:6379/0" });
await r.connect();
//@ The burst lets somebody be quick for a moment, as when a page loads ten things.
const PLANS = { free: { rate: 2, burst: 4, jobs: 1 }, team: { rate: 20, burst: 40, jobs: 3 } };
const tenants = { small: PLANS.free, whale: PLANS.team };
type Tenant = keyof typeof tenants;

const BUCKET = await r.scriptLoad(`
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
local ok = tokens >= 1
if ok then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
if ok then return {1, '0'} end
return {0, tostring((1 - tokens) / rate)}
`);

const SLOT = await r.scriptLoad(`
//@ Each running job has an end written beside it. If the worker dies, its place becomes free after that.
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
//@ Count and take a place in one step, so that two servers cannot take the last place together.
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
return 1
`);

async function request(tenant: Tenant, now: number): Promise<string> {
  const p = tenants[tenant];
  const answer = await r.evalSha(BUCKET, { keys: [`rate:${tenant}`], arguments: [`${p.rate}`, `${p.burst}`, `${now}`] });
  const [ok, wait] = answer as [number, string];
  //@ Tell the client how long to wait, in the header Retry-After.
  return ok ? "200" : `429 try again in ${Number(wait).toFixed(1)} s`;
}

async function begin(tenant: Tenant, job: string, now: number, lease = 300): Promise<string> {
  const ok = await r.evalSha(SLOT, { keys: [`jobs:${tenant}`], arguments: [`${now}`, `${tenants[tenant].jobs}`, `${now + lease}`, job] });
  return ok ? "started" : "waits";
}

async function requests(tenant: Tenant, now: number, count: number): Promise<string[]> {
  const answers: string[] = [];
  for (let i = 0; i < count; i++) answers.push(await request(tenant, now));
  return answers;
}

const answers = await requests("whale", 100, 60);
console.log("whale sends 60 requests at once:", answers.filter((a) => a === "200").length, "served, the next answer:", answers.at(-1));
console.log("small, in the same moment:      ", await requests("small", 100, 5));
console.log("small, one second later:        ", await requests("small", 101, 3));

const exports: string[] = [];
for (let i = 0; i < 4; i++) exports.push(await begin("whale", `export-${i}`, 100));
console.log("whale starts four exports:      ", exports);
console.log("small starts one:               ", await begin("small", "export-1", 100));
await r.zRem("jobs:whale", "export-0");
console.log("one of the whale is finished:   ", await begin("whale", "export-3", 160));
console.log("a worker died without a word:   ", await begin("small", "export-2", 200), "| after its lease:", await begin("small", "export-2", 401));
await r.close();
