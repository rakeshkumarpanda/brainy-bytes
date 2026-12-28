# 8.5 Design nearby search and ride hailing
# Program "drivers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Moving drivers in a real Redis: write a position, find the nearest, and get rid of ghosts.
import os
import random
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(3)
NOW = 1_800_000_000                                           # we play with our own clock, in seconds


def report(driver, lon, lat, at):
    pipe = r.pipeline()
    pipe.geoadd("pos:blr", (lon, lat, driver))                # where the driver is, the old place is overwritten
    pipe.zadd("seen:blr", {driver: at})                       # when we heard of the driver last
    pipe.execute()


def nearest(lon, lat, km, n):
    return r.geosearch("pos:blr", longitude=lon, latitude=lat, radius=km, unit="km", withdist=True, sort="ASC", count=n)


def sweep(now, silence=30):
    quiet = r.zrange("seen:blr", "-inf", now - silence, byscore=True)
    if quiet:
        r.zrem("pos:blr", *quiet)
        r.zrem("seen:blr", *quiet)
    return len(quiet)


for i in range(5000):
    report(f"d{i}", random.uniform(77.45, 77.75), random.uniform(12.85, 13.10), NOW - random.randrange(5))
report("ghost", 77.6051, 12.9712, NOW - 600)                  # this phone fell silent ten minutes ago

print("drivers known:", r.zcard("pos:blr"))
print("one position is one number:", int(r.zscore("pos:blr", "ghost")), "and as text", r.geohash("pos:blr", "ghost")[0])
print("before the sweep:", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 3)])
print("swept away:", sweep(NOW))
print("after the sweep: ", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 3)])

report("d42", 77.6052, 12.9713, NOW + 4)                      # driver 42 moves next to us
print("d42 has moved:   ", [(d, f"{km * 1000:.0f} m") for d, km in nearest(77.6050, 12.9712, 2, 1)], "known:", r.zcard("pos:blr"))

start, pipe = time.perf_counter(), r.pipeline(transaction=False)
for i in range(100_000):
    pipe.geoadd("pos:blr", (random.uniform(77.45, 77.75), 12.97, f"d{i % 5000}"))
    if i % 500 == 499:
        pipe.execute()
print(f"positions written per second by one client, in groups of 500: about {round(100_000 / (time.perf_counter() - start), -4):,.0f}")
