# 2.2 Caching patterns and failures
# Program "aside.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Cache-aside on a real Redis in front of a real Postgres. We count every query that reaches the database.
import json
import os

import psycopg
import redis

cache = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
db = psycopg.connect(os.environ.get("SD_PG_DSN", "dbname=postgres"), autocommit=True)
db.execute("CREATE TABLE product (id int PRIMARY KEY, name text, price int)")
db.execute("INSERT INTO product VALUES (1, 'teapot', 450), (2, 'cup', 120)")
queries = 0


def get_product(pid):
    global queries
    key = f"product:{pid}"
    text = cache.get(key)                                  # 1. look in the cache
    if text is not None:
        return json.loads(text), "hit"
    queries += 1                                           # 2. on a miss, ask the database
    row = db.execute("SELECT name, price FROM product WHERE id = %s", (pid,)).fetchone()
    value = {"name": row[0], "price": row[1]} if row else None
    cache.set(key, json.dumps(value), ex=60 if row else 5)  # 3. leave a copy, with an expiry time
    return value, "miss"


def set_price(pid, price):
    db.execute("UPDATE product SET price = %s WHERE id = %s", (price, pid))   # first the truth
    cache.delete(f"product:{pid}")                                           # then remove the copy


for pid in (1, 1, 2, 1):
    print("read", pid, *get_product(pid))
print("seconds the copy may still live:", cache.ttl("product:1"))
set_price(1, 500)
print("price changed in the database, copy deleted")
for pid in (1, 1):
    print("read", pid, *get_product(pid))
for pid in (99, 99):
    print("read", pid, *get_product(pid))
print("reads: 8, queries at the database:", queries)
