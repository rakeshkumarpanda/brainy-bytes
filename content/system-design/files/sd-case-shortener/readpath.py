# 8.1 URL shortener and pastebin
# Program "readpath.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The read path on a real Postgres and a real Redis: how many questions reach the database?
import hashlib
import os
import random

import psycopg
import redis

db = psycopg.connect(os.environ.get("SD_PG_DSN", "postgresql://localhost/postgres"), autocommit=True)
cache = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
random.seed(4)
LETTERS = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
codes = list({"".join(random.choices(LETTERS, k=7)) for _ in range(5000)})
codes.sort()
db.execute("CREATE TABLE link (code text PRIMARY KEY, target text NOT NULL)")
with db.cursor() as cur, cur.copy("COPY link FROM STDIN") as copy:
    for code in codes:
        copy.write_row((code, f"https://example.com/{code}"))

BITS = 10 * len(codes)                             # a Bloom filter: ten bits for each link, seven marks
bloom = bytearray(BITS // 8 + 1)


def places(code):
    h = hashlib.sha256(code.encode()).digest()
    return [int.from_bytes(h[i * 4:i * 4 + 4], "big") % BITS for i in range(7)]


for code in codes:
    for p in places(code):
        bloom[p // 8] |= 1 << p % 8

asked = 0


def find(code):
    global asked
    asked += 1
    row = db.execute("SELECT target FROM link WHERE code = %s", (code,)).fetchone()
    return row[0] if row else None


def resolve(code, use_bloom):
    if use_bloom and not all(bloom[p // 8] >> p % 8 & 1 for p in places(code)):
        return None                                # surely never given out
    known = cache.get("l:" + code)
    if known is not None:
        return known or None                       # an empty text means: we know that it does not exist
    target = find(code)
    cache.set("l:" + code, target or "", ex=3600 if target else 30)
    return target


def play(name, clicks, use_bloom=False):
    global asked
    asked = 0
    for code in clicks:
        resolve(code, use_bloom)
    print(f"{name:44s} {len(clicks):6,} clicks, {asked:5,} questions to Postgres")


people = random.choices(codes, weights=[1 / rank for rank in range(1, len(codes) + 1)], k=30000)
top = set(codes[:50])
print(f"the 50 most popular of 5,000 links get {sum(c in top for c in people) / len(people):.0%} of the clicks")
play("people, cache empty at the start", people)
play("the same people again, cache warm", people)
same = ["AAAAAAA"] * 3000
play("a robot repeats one code that does not exist", same)
robot = ["".join(random.choices(LETTERS, k=7)) for _ in range(3000)]
play("a robot tries 3,000 different codes", robot)
cache.flushdb()
play("the same robot, with a Bloom filter in front", robot, use_bloom=True)
