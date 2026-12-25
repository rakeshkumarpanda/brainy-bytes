# 2.2 Caching patterns and failures
# Program "race.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The stale set. A slow reader puts an old price into the cache after the writer has deleted it.
# We play the unlucky order step by step on a real Redis, first without and then with a lease.
import os
import uuid

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
database = {"price": 450}

# Store the value only if the token from our own miss is still there. Redis runs a script without interruption.
SET_WITH_LEASE = r.register_script("""
if redis.call('GET', KEYS[2]) == ARGV[1] then
  redis.call('SET', KEYS[1], ARGV[2], 'EX', 60)
  redis.call('DEL', KEYS[2])
  return 1
end
return 0
""")


def play(with_lease):
    r.delete("price", "price:lease")
    database["price"] = 450
    token = uuid.uuid4().hex
    print("reader: looks in the cache and finds", r.get("price"))
    if with_lease:
        r.set("price:lease", token, nx=True, ex=10)       # the miss gives the reader a token
    seen = database["price"]
    print("reader: reads", seen, "from the database and is then held up")
    database["price"] = 500
    r.delete("price", "price:lease")                      # a write deletes the copy and the token
    print("writer: sets the price to 500 and deletes the copy")
    if with_lease:
        stored = SET_WITH_LEASE(keys=["price", "price:lease"], args=[token, seen])
        print("reader: wants to store", seen, "->", "stored" if stored else "refused, the token is gone")
    else:
        r.set("price", seen, ex=60)
        print("reader: stores", seen)
    print("result: cache", r.get("price"), "database", database["price"])


print("without a lease")
play(False)
print("with a lease")
play(True)
