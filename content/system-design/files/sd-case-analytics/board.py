# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Program "board.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A leaderboard for 200,000 players on a real Redis: the top, my place, my neighbours, and what happens with equal points.
import os
import random

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
rnd = random.Random(11)
points = {f"p{n:06d}": rnd.randrange(1_000_000) for n in range(200_000)}
names = list(points)
for i in range(0, len(names), 10_000):
    r.zadd("board", {n: points[n] for n in names[i:i + 10_000]})

print("top three:", r.zrevrange("board", 0, 2, withscores=True))
me = "p123456"
place = r.zrevrank("board", me)
print(f"{me} has {points[me]:,} points and place {place + 1:,}")
print("counted by hand:", 1 + sum((v, n) > (points[me], me) for n, v in points.items()))
print("around me:", [(n, int(s)) for n, s in r.zrevrange("board", place - 1, place + 1, withscores=True)])
r.zincrby("board", 5_000, me)
print("after 5,000 more points: place", format(r.zrevrank("board", me) + 1, ","))

# Equal points: Redis orders by the name. Fair is who was there first, so we hide the time in the score.
END = 2_000_000_000                                            # some second far in the future
for name, pts, second in (("adam", 500, 1_800_000_000), ("zoe", 500, 1_800_000_060)):
    r.zadd("plain", {name: pts})
    r.zadd("fair", {name: pts * 2**31 + (END - second)})       # earlier means a larger rest
print("equal points, plain:", r.zrevrange("plain", 0, -1), "  with the time:", r.zrevrange("fair", 0, -1))
print("points of adam:", int(r.zscore("fair", "adam")) // 2**31, f"  exact up to {2**53 // 2**31:,} points")
