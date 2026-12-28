# 3.1 Fast and async Django: queries, fetch modes, cache, ASGI
# Example "dj_stampede" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# A popular value runs out, and 50 requests notice it at the same moment. Three ways to rebuild it.
# pip install django redis
import os
import threading
import time

import django
from django.conf import settings

settings.configure(CACHES={"default": {"BACKEND": "django.core.cache.backends.redis.RedisCache",
                                       "LOCATION": os.environ.get("REDIS_URL", "redis://localhost:6379/0")}})
django.setup()
from django.core.cache import cache

built, guard = [], threading.Lock()


def expensive():
    with guard:
        built.append(1)
    time.sleep(0.3)                                        # stands for a heavy report in the database
    return f"report {len(built)}"


def plain(key):
    value = cache.get(key)
    if value is None:
        value = expensive()
        cache.set(key, value, 60)
    return value


def with_lock(key):
    while (value := cache.get(key)) is None:
        if cache.add(key + ":lock", 1, timeout=10):        # only one request can create this key
            try:
                if (value := cache.get(key)) is None:      # look again: somebody may have finished just before
                    value = expensive()
                    cache.set(key, value, 60)
            finally:
                cache.delete(key + ":lock")
            return value
        time.sleep(0.02)                                   # the others look again in a moment
    return value


def serve_old(key, fresh_for=60, keep_for=3600):
    value, fresh_until = cache.get(key) or (None, 0)
    if time.time() > fresh_until and (value is None or cache.add(key + ":lock", 1, timeout=10)):
        value = expensive()
        cache.set(key, (value, time.time() + fresh_for), keep_for)
        cache.delete(key + ":lock")
    return value


def crowd(title, get, key):
    built.clear()
    waited, start = [], threading.Barrier(50)

    def request():
        start.wait()
        begin = time.perf_counter()
        get(key)
        waited.append(time.perf_counter() - begin)
    threads = [threading.Thread(target=request) for _ in range(50)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    quick = sum(w < 0.25 for w in waited)
    print(f"{title:34} the report was built {len(built):2} times, {quick:2} of 50 did not have to wait")


crowd("1. every request builds it", plain, "a")
crowd("2. one builds, the others wait", with_lock, "b")
cache.set("c", ("old report", time.time() - 1), 3600)      # not fresh any more, and still there
crowd("3. one builds, the others get old", serve_old, "c")
print("   afterwards the cache holds:", cache.get("c")[0])
