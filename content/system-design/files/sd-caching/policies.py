# 2.2 Caching patterns and failures
# Program "policies.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The same day of traffic against a real Redis with a memory limit, once for each eviction policy.
# 300 popular products are read all day. In between, a robot reads 6,000 other products once each.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"))
VALUE = b"x" * 1000                                        # each product page is 1,000 bytes


def read(key):
    if r.get(key) is not None:
        return True
    r.set(key, VALUE, ex=3600)                             # a miss: load it and keep a copy
    return False


def one_day(policy):
    random.seed(1)
    r.flushall()
    r.config_set("maxmemory", 0)
    r.config_set("maxmemory-policy", policy)
    r.config_set("maxmemory", r.info("memory")["used_memory"] + 700_000)      # room for a few hundred pages
    for _ in range(6000):                                  # the morning: only people
        read(f"popular:{random.randrange(300)}")
    before = r.info("stats")["evicted_keys"]
    hits = 0
    for i in range(6000):                                  # the robot arrives, people go on
        read(f"robot:{i}")
        hits += read(f"popular:{random.randrange(300)}")
    evicted = r.info("stats")["evicted_keys"] - before
    return hits / 6000, r.dbsize(), evicted


for policy in ("allkeys-lru", "allkeys-lfu", "allkeys-random"):
    rate, keys, evicted = one_day(policy)
    print(f"{policy:15s} hit rate of people {rate:4.0%}   keys in memory about {round(keys, -2)}, evicted about {round(evicted, -3)}")

r.config_set("maxmemory-policy", "allkeys-lfu")
r.config_set("maxmemory", 0)
r.flushall()
r.set("quiet", "some text")
r.set("busy", "some text")
for _ in range(1000):
    r.get("busy")
print("LFU counter after 0 reads:", r.object("freq", "quiet"), "and after 1,000 reads: about", round(r.object("freq", "busy"), -1))

r.config_set("maxmemory-policy", "noeviction")
r.config_set("maxmemory", r.info("memory")["used_memory"] + 50_000)
try:
    for i in range(1000):
        r.set(f"fill:{i}", VALUE)
except redis.exceptions.OutOfMemoryError as e:
    print("noeviction:", e)
r.config_set("maxmemory", 0)                               # leave the server as we found it
r.flushall()
