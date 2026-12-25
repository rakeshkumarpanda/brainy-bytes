# 2.6 Rate limiting and load shedding
# Program "race.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 20 requests of one customer arrive on many app servers in the same moment. The limit is 10.
import os
import threading

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
LIMIT, CROWD = 10, 20
together = threading.Barrier(CROWD)


def look_then_write(key):
    count = int(r.get(key) or 0)
    together.wait()                       # the unlucky moment: everybody has looked, nobody has written
    if count >= LIMIT:
        return False
    r.set(key, count + 1, ex=60)
    return True


def one_step(key):
    count = r.incr(key)                   # Redis adds and answers in one step
    together.wait()
    if count == 1:
        r.expire(key, 60)
    return count <= LIMIT


def crowd(rule):
    answers = []
    team = [threading.Thread(target=lambda: answers.append(rule(rule.__name__))) for _ in range(CROWD)]
    for t in team:
        t.start()
    for t in team:
        t.join()
    print(f"{rule.__name__:16s} allowed {sum(answers):2d} of {CROWD}, the counter in Redis says {r.get(rule.__name__)}")


crowd(look_then_write)
crowd(one_step)
