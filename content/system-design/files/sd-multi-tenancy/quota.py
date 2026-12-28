# 6.5 Multi-tenancy: many customers on one system
# Program "quota.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Two limits for each customer: requests in a second, and expensive jobs at the same time. The plan decides the numbers.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
PLANS = {"free": {"rate": 2, "burst": 4, "jobs": 1}, "team": {"rate": 20, "burst": 40, "jobs": 3}}
tenants = {"small": "free", "whale": "team"}

BUCKET = r.register_script("""
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local rate, burst, now = tonumber(ARGV[1]), tonumber(ARGV[2]), tonumber(ARGV[3])
local tokens = math.min(burst, (tonumber(b[1]) or burst) + (now - (tonumber(b[2]) or now)) * rate)
local ok = tokens >= 1
if ok then tokens = tokens - 1 end
redis.call('HSET', KEYS[1], 'tokens', tostring(tokens), 'at', tostring(now))
redis.call('EXPIRE', KEYS[1], math.ceil(burst / rate) + 1)
if ok then return {1, '0'} end
return {0, tostring((1 - tokens) / rate)}
""")

SLOT = r.register_script("""
redis.call('ZREMRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])         -- slots of workers that died
if redis.call('ZCARD', KEYS[1]) >= tonumber(ARGV[2]) then return 0 end
redis.call('ZADD', KEYS[1], ARGV[3], ARGV[4])
return 1
""")


def request(tenant, now):
    p = PLANS[tenants[tenant]]
    ok, wait = BUCKET(keys=[f"rate:{tenant}"], args=[p["rate"], p["burst"], now])
    return "200" if ok else f"429 try again in {float(wait):.1f} s"


def begin(tenant, job, now, lease=300):
    ok = SLOT(keys=[f"jobs:{tenant}"], args=[now, PLANS[tenants[tenant]]["jobs"], now + lease, job])
    return "started" if ok else "waits"


answers = [request("whale", 100.0) for _ in range(60)]
print("whale sends 60 requests at once:", answers.count("200"), "served, the next answer:", answers[-1])
print("small, in the same moment:      ", [request("small", 100.0) for _ in range(5)])
print("small, one second later:        ", [request("small", 101.0) for _ in range(3)])
print("whale starts four exports:      ", [begin("whale", f"export-{i}", 100) for i in range(4)])
print("small starts one:               ", begin("small", "export-1", 100))
r.zrem("jobs:whale", "export-0")
print("one of the whale is finished:   ", begin("whale", "export-3", 160))
print("a worker died without a word:   ", begin("small", "export-2", 200), "| after its lease:", begin("small", "export-2", 401))
