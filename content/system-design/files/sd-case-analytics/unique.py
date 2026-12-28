# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Program "unique.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# How many different people saw the ad. The same people come back in other hours, so hours cannot simply be added.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(3)
truth, by_hour = set(), 0
for hour in range(6):
    people = [f"user{rnd.randrange(150_000)}" for _ in range(60_000)]            # 60,000 views in each hour
    truth.update(people)
    by_hour += len(set(people))
    for i in range(0, len(people), 5_000):
        r.pfadd(f"seen:{hour}", *people[i:i + 5_000])                            # the sketch
        r.sadd("exact", *people[i:i + 5_000])                                    # the full list

hours = [f"seen:{h}" for h in range(6)]
print("views:                    ", 6 * 60_000)
print("different people, exact:  ", len(truth))
print("the six hours added up:   ", by_hour)
guess = r.pfcount(*hours)
print("six sketches put together:", guess, f"  error {abs(guess - len(truth)) / len(truth):.1%}")
print("one sketch needs", r.memory_usage("seen:0") // 1000, "KB, the full list", r.memory_usage("exact", samples=0) // 1000, "KB")
