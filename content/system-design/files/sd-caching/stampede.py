# 2.2 Caching patterns and failures
# Program "stampede.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# One popular page expires, and 50 readers want it in the same moment. Building the page takes 0.2 s.
import os
import threading
import time
import uuid

import redis

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
built = 0
counter = threading.Lock()
UNLOCK = r.register_script("if redis.call('GET', KEYS[1]) == ARGV[1] then return redis.call('DEL', KEYS[1]) end return 0")


def build_page():
    global built
    with counter:
        built += 1
    time.sleep(0.2)                                        # an expensive query
    return "front page"


def naive():
    page = r.get("page")
    if page is None:
        page = build_page()
        r.set("page", page, ex=60)
    return page


def one_builder():
    for _ in range(100):
        page = r.get("page")
        if page is not None:
            return page
        token = uuid.uuid4().hex
        if r.set("page:lock", token, nx=True, ex=5):       # only one reader can create the key
            page = build_page()
            r.set("page", page, ex=60)
            UNLOCK(keys=["page:lock"], args=[token])       # give back only our own lock
            return page
        time.sleep(0.02)                                   # the others wait a little and look again


def stale_is_fine():
    page = r.hgetall("page2")
    if float(page["fresh_until"]) > time.time():
        return page["text"]
    if r.set("page2:lock", 1, nx=True, ex=5):              # one reader renews it
        r.hset("page2", mapping={"text": build_page(), "fresh_until": time.time() + 60})
    return page["text"]                                    # all others get the old page at once


def crowd(reader):
    global built
    built = 0
    times = []
    def visit():
        start = time.perf_counter()
        assert reader() == "front page"
        times.append(time.perf_counter() - start)
    people = [threading.Thread(target=visit) for _ in range(50)]
    for p in people:
        p.start()
    for p in people:
        p.join()
    quick = sum(t < 0.15 for t in times)
    print(f"{reader.__name__:14s} page built {built:2d} times, readers served at once: {quick}")


r.ping()
crowd(naive)
r.delete("page")
crowd(one_builder)
r.hset("page2", mapping={"text": "front page", "fresh_until": time.time() - 1})      # it has just expired
crowd(stale_is_fine)
