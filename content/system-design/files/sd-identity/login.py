# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "login.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# A login that does not talk too much. Unknown names cost the same time, and guesses are counted for each account and address.
import os
import time

import redis
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

r = redis.from_url(os.environ.get("SD_REDIS_URL", "redis://127.0.0.1:6379/0"), decode_responses=True)
hasher = PasswordHasher(memory_cost=19 * 1024, time_cost=2, parallelism=1)
users = {"asha": hasher.hash("tea-and-rain-7")}
NOBODY = hasher.hash("a password that belongs to nobody")
SAME = "Name or password is wrong."


def failures(key, seconds):
    n = r.incr(key)
    if n == 1:
        r.expire(key, seconds)                                  # the count forgets itself
    return n


def login(name, password, address):
    if int(r.get(f"fail:{name}:{address}") or 0) >= 5 or int(r.get(f"fail:from:{address}") or 0) >= 20:
        return 429, "Too many tries. Please wait a few minutes."
    stored = users.get(name, NOBODY)                            # unknown names are checked against nobody's password
    try:
        good = hasher.verify(stored, password) and name in users
    except VerifyMismatchError:
        good = False
    if not good:
        failures(f"fail:{name}:{address}", 900)
        failures(f"fail:from:{address}", 900)
        return 401, SAME
    r.delete(f"fail:{name}:{address}")
    return 200, "Welcome."


def seconds(name):
    start = time.perf_counter()
    for i in range(5):
        login(name, "wrong", f"test-{name}-{i}")
    return time.perf_counter() - start


print("right password:   ", *login("asha", "tea-and-rain-7", "203.0.113.5"))
print("wrong password:   ", *login("asha", "nope", "203.0.113.5"))
print("unknown name:     ", *login("zoe", "nope", "203.0.113.5"))
known, unknown = seconds("asha"), seconds("zoe")
print("the times differ by less than half:", 0.5 < known / unknown < 2)
answers = [login("asha", f"guess {i}", "198.51.100.9")[0] for i in range(7)]
print("seven guesses from one address:", answers)
print("Asha herself, from her own home:", *login("asha", "tea-and-rain-7", "203.0.113.5"))
answers = [login(f"user{i}", "sunshine", "198.51.100.77")[0] for i in range(22)]
print("one password, 22 names, one address:", answers.count(401), "refused,", answers.count(429), "stopped")
