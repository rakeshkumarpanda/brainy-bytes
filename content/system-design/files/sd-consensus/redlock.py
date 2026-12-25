# 4.4 Consensus, leases and coordination
# Program "redlock.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# The lock on five independent Redis servers, step by step, and two bad days.
import os
import random
import subprocess
import time

import redis

BASE = int(os.environ.get("SD_HTTP_PORT", "8500"))
PORTS = [BASE + i for i in range(1, 6)]
running = {}


def start(port):
    running[port] = subprocess.Popen(["redis-server", "--port", str(port), "--save", "", "--loglevel", "warning"],
                                     stdout=subprocess.DEVNULL)
    while True:
        try:
            return redis.Redis(port=port).ping()
        except redis.ConnectionError:
            time.sleep(0.02)


def stop(port):
    running.pop(port).kill()
    time.sleep(0.05)


def lock(name, ttl, unreachable=()):
    """Steps 1 to 5: note the time, ask all, count, subtract the time that is gone, give back on failure."""
    secret, begin, got = f"{name}-{random.getrandbits(64)}", time.monotonic(), []
    for n, port in enumerate(PORTS, 1):
        if n in unreachable:
            continue
        try:
            if redis.Redis(port=port, socket_timeout=0.05).set("room", secret, nx=True, px=ttl):
                got.append(n)
        except redis.RedisError:
            pass
    left = ttl - (time.monotonic() - begin) * 1000 - (ttl * 0.01 + 2)
    if len(got) >= 3 and left > 0:
        print(f"   {name} holds the lock with servers {got}")
        return True
    for port in PORTS:
        try:
            r = redis.Redis(port=port, socket_timeout=0.05)
            if (r.get("room") or b"").decode() == secret:
                r.delete("room")
        except redis.RedisError:
            pass
    print(f"   {name} gets only servers {got} and gives them back")
    return False


def fresh():
    for port in PORTS:
        redis.Redis(port=port).flushall()


for port in PORTS:
    start(port)
try:
    print("a good day")
    lock("Asha", 10_000)
    lock("Bilal", 10_000)

    print("two servers are dead")
    fresh()
    stop(PORTS[3]), stop(PORTS[4])
    lock("Asha", 10_000)
    start(PORTS[3]), start(PORTS[4])

    print("Asha cannot reach 4 and 5, and server 3 restarts without a disk")
    fresh()
    lock("Asha", 10_000, unreachable=(4, 5))
    stop(PORTS[2])
    start(PORTS[2])
    lock("Bilal", 10_000)

    print("the same, but server 3 stays away until every old lock is over")
    fresh()
    lock("Asha", 1_000, unreachable=(4, 5))
    stop(PORTS[2])
    lock("Bilal", 1_000)
    time.sleep(1)
    start(PORTS[2])
    lock("Bilal", 1_000)
finally:
    for p in running.values():
        p.kill()
