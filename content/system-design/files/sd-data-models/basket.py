# 3.2 Choosing a data model
# Program "basket.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Three jobs for a key value store: a session that expires, a basket, and a list of best sellers. On a real Redis.
import json
import os
import time

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

# 1. A session: one key, one value, and a time to live
r.set("session:ab12", json.dumps({"user": 7, "name": "Asha"}), px=300)      # 300 milliseconds
print("session now:       ", r.get("session:ab12"))
time.sleep(0.4)
print("after 0.4 seconds: ", r.get("session:ab12"))

# 2. A basket: a hash, so that one item can change without rewriting the others
r.hset("basket:7", mapping={"book:10": 1, "book:11": 2})
r.hincrby("basket:7", "book:10", 1)
print("basket of user 7:  ", r.hgetall("basket:7"))

# 3. Best sellers: a sorted set keeps its members in order of their score
for book, sold in (("Dune", 41), ("Emma", 17), ("The Hobbit", 63), ("Dune", 5)):
    r.zincrby("sold:2026-12", sold, book)
print("top two:           ", r.zrevrange("sold:2026-12", 0, 1, withscores=True))

# 4. The question that this model cannot answer directly
for u in range(100, 1100):
    r.hset(f"basket:{u}", mapping={f"book:{u % 40}": 1})
asked = found = 0
for key in r.scan_iter("basket:*", count=500):
    asked += 1
    found += r.hexists(key, "book:10")
print(f"who has book 10 in the basket? looked into {asked:,} baskets to find {found}")
