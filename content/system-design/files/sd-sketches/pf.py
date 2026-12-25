# 3.8 Sketches: Bloom, count-min and HyperLogLog
# Program "pf.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import os

import redis

r = redis.Redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)


def visitors(day):                       # 40,000 each day, and half of them come back the next day
    return [f"user:{i}" for i in range(day * 20_000, day * 20_000 + 40_000)]


for day in range(7):
    people = visitors(day)
    for i in range(0, len(people), 1000):
        r.pfadd(f"day:{day}", *people[i:i + 1000])
        r.sadd(f"exact:{day}", *people[i:i + 1000])

week = [f"day:{d}" for d in range(7)]
exact = r.scard("exact:0")
print("monday exactly", exact, " by the sketch", r.pfcount("day:0"))
print("bytes of the set above 1 million:", r.memory_usage("exact:0", samples=0) > 1_000_000, " bytes of the sketch", r.strlen("day:0"))

truth = len(r.sunion([f"exact:{d}" for d in range(7)]))
print("sum of the seven days", sum(r.pfcount(d) for d in week), " which counts people twice")
print("the week exactly", truth, " by the sketches", r.pfcount(*week))
r.pfmerge("week", *week)
print("one merged sketch for the week:", r.pfcount("week"), "in", r.strlen("week"), "bytes")
print("does adding an old visitor change anything:", bool(r.pfadd("day:0", "user:1")))
