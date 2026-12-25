# 2.6 Rate limiting and load shedding
# Program "lua.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A token bucket that all app servers share. The whole decision runs inside Redis.
import os
import threading
import time

import redis

URL = os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0")
TAKE = """
local size, rate = tonumber(ARGV[1]), tonumber(ARGV[2])
local t = redis.call('TIME')
local now = t[1] * 1000 + math.floor(t[2] / 1000)
local b = redis.call('HMGET', KEYS[1], 'tokens', 'at')
local tokens = tonumber(b[1]) or size
local at = tonumber(b[2]) or now
tokens = math.min(size, tokens + (now - at) * rate / 1000)
local wait = 0
if tokens >= 1 then
  tokens = tokens - 1
else
  wait = math.ceil((1 - tokens) * 1000 / rate)
end
redis.call('HSET', KEYS[1], 'tokens', tokens, 'at', now)
redis.call('PEXPIRE', KEYS[1], math.ceil(size * 1000 / rate))
return {wait == 0 and 1 or 0, math.floor(tokens), wait}
"""


class AppServer:
    def __init__(self):
        self.redis = redis.from_url(URL)
        self.take = self.redis.register_script(TAKE)

    def ask(self, customer, size=20, rate=10):
        ok, left, wait_ms = self.take(keys=[f"limit:{{{customer}}}"], args=[size, rate])
        return ok, left, wait_ms


servers = [AppServer() for _ in range(3)]


def rush(n):
    """n requests of one customer, spread over the three servers, all at once"""
    answers = []
    team = [threading.Thread(target=lambda s=servers[i % 3]: answers.append(s.ask("asha"))) for i in range(n)]
    for t in team:
        t.start()
    for t in team:
        t.join()
    return sum(ok for ok, _, _ in answers)


print("a rush of 60 requests: allowed", rush(60))
print("one more:", "allowed" if servers[0].ask("asha")[0] else "refused with a waiting time")
print("another customer:", "allowed, tokens left " + str(servers[1].ask("ben")[1]))
time.sleep(1.02)
print("a second later, 60 again: allowed", rush(60))
r = servers[0].redis
print("keys in Redis:", sorted(k.decode() for k in r.keys()), " life of the key at most", 1000 * 20 // 10, "ms")
start = time.perf_counter()
for i in range(2000):
    servers[0].ask(f"user{i % 100}", size=1000, rate=1000)
print("one decision takes less than a millisecond:", (time.perf_counter() - start) / 2000 < 0.001)
