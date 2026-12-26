# 8.6 Design ticket booking and flash sales
# Program "flash.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A flash sale: 5,000 people, 100 phones, one real Redis. First the careless way, then one script that cannot be interrupted.
import os
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)

TAKE = r.register_script("""
if redis.call('SISMEMBER', KEYS[2], ARGV[1]) == 1 then return 'already' end
if tonumber(redis.call('GET', KEYS[1])) < 1 then return 'sold out' end
redis.call('DECR', KEYS[1])
redis.call('SADD', KEYS[2], ARGV[1])
redis.call('XADD', KEYS[3], '*', 'buyer', ARGV[1])
return 'yes'
""")


def careless(buyer):
    if int(r.get("stock")) > 0:                                # others look at the same moment
        r.decr("stock")
        r.xadd("orders", {"buyer": buyer})
        return "yes"
    return "sold out"


def script(buyer):
    return TAKE(keys=["stock", "buyers", "orders"], args=[buyer])


def sale(way, buyers):
    r.flushall()
    r.set("stock", 100)
    answers, line = [], iter(buyers)
    guard = threading.Lock()

    def worker():
        while True:
            with guard:
                b = next(line, None)
            if b is None:
                return
            answers.append(way(b))

    crowd = [threading.Thread(target=worker) for _ in range(40)]
    for t in crowd:
        t.start()
    for t in crowd:
        t.join()
    return answers


people = [f"p{n}" for n in range(5000)]
answers = sale(careless, people)
print("careless: more than 100 phones sold?", r.xlen("orders") > 100, "  stock below zero?", int(r.get("stock")) < 0)

answers = sale(script, people + people[:300])                  # 300 people press twice
print("script:   sold", r.xlen("orders"), "  stock", r.get("stock"), "  answers:",
      {a: answers.count(a) for a in ("yes", "sold out")}, "  different buyers", r.scard("buyers"))
print("asked again:", TAKE(keys=["stock", "buyers", "orders"], args=[r.srandmember("buyers")]))

first = r.xrange("orders", count=1)[0]
print("the first order waits in the stream:", first[1]["buyer"].startswith("p"), "and", r.xlen("orders"), "orders are ready for the workers")
