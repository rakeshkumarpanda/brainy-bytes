# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Program "passwords.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Passwords in Argon2id: store, check, and move an old account to the stronger form when its owner logs in.
import hashlib
import hmac
import time

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerifyMismatchError

hasher = PasswordHasher(memory_cost=19 * 1024, time_cost=2, parallelism=1, type=Type.ID)   # 19 MiB, two rounds, one lane

old = "sha1$" + hashlib.sha1(b"tea-and-rain-7").hexdigest()                 # how this company stored it in 2009
weak = PasswordHasher(memory_cost=8 * 1024, time_cost=1, parallelism=1).hash("river-stone-42")
users = {"asha": old, "ben": weak}


def check(name, password):
    stored = users[name]
    if stored.startswith("sha1$"):
        good = hmac.compare_digest(stored[5:], hashlib.sha1(password.encode()).hexdigest())
    else:
        try:
            good = hasher.verify(stored, password)                          # salt and costs stand inside the stored text
        except (VerifyMismatchError, InvalidHashError):
            good = False
    if good and (stored.startswith("sha1$") or hasher.check_needs_rehash(stored)):
        users[name] = hasher.hash(password)                                 # now we know the password, so use the moment
        print(f"   {name}: moved to the new form")
    return good


print("the parts of a stored password:", hasher.hash("anything").split("$")[1:4])
a, b = hasher.hash("same"), hasher.hash("same")
print("the same password twice gives the same text:", a == b, "| both can be checked:", hasher.verify(a, "same"), hasher.verify(b, "same"))
for name, password in (("asha", "wrong"), ("asha", "tea-and-rain-7"), ("asha", "tea-and-rain-7"), ("ben", "river-stone-42")):
    print(name, "->", check(name, password), "| stored as", users[name].split("$")[0] or users[name].split("$")[1])

start = time.perf_counter()
for i in range(200_000):
    hashlib.sha1(b"guess%d" % i).digest()
fast = (time.perf_counter() - start) / 200_000
start = time.perf_counter()
for i in range(10):
    hasher.hash("guess")
slow = (time.perf_counter() - start) / 10
print("Argon2id costs at least 10,000 times as much as SHA-1 here:", slow / fast > 10_000)
print("and one login still takes less than half a second:", slow < 0.5)
