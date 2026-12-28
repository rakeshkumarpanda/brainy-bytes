# 2.7 Search and typeahead
# Program "suggest.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Suggestions from a real Redis, in two ways: one sorted list of all words, and a small ranking for each prefix.
import os

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
searches = {"team": 95, "tea": 90, "teacher": 80, "toy": 70, "teapot": 60, "ten": 40, "table": 85, "teal": 5}

r.zadd("words", {word: 0 for word in searches})                       # equal scores, so sorted by name
print("by name  tea:", r.zrange("words", "[tea", "[tea\xff", bylex=True))

TOP = 5
for word, count in searches.items():
    for end in range(1, len(word) + 1):
        key = "top:" + word[:end]
        r.zadd(key, {word: count})
        r.zremrangebyrank(key, 0, -TOP - 1)                          # keep only the best five
print("by count te :", r.zrevrange("top:te", 0, 2))
print("by count tea:", r.zrevrange("top:tea", 0, 2))


def searched(word, times):
    for end in range(1, len(word) + 1):
        r.zincrby("top:" + word[:end], times, word)
        r.zremrangebyrank("top:" + word[:end], 0, -TOP - 1)


searched("teapot", 100)                                               # a teapot is in the news today
print("a day later :", r.zrevrange("top:te", 0, 2, withscores=True))
print("in top:t     :", r.zscore("top:t", "teapot"))
print("keys for prefixes:", len(r.keys("top:*")))
