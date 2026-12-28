# 7.3 Changing code and settings safely
# Example "flags" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Who gets the new checkout? The same person must get the same answer each time, on every server.
import hashlib


def bucket(flag, user):                                     # a number from 0 to 99 that never changes
    return int(hashlib.sha256(f"{flag}:{user}".encode()).hexdigest(), 16) % 100


def is_on(flag, user, percent):
    return bucket(flag, user) < percent


users = [f"u{i}" for i in range(1, 2001)]
print("buckets for new-checkout:", {u: bucket("new-checkout", u) for u in users[:5]})

before = set()
for percent in (1, 5, 25, 100, 0):
    now = {u for u in users if is_on("new-checkout", u, percent)}
    print(f"{percent:3d} percent: {len(now):4d} users on, {len(before - now):4d} of the earlier ones lost it")
    before = now

a = {u for u in users if is_on("new-checkout", u, 5)}
b = {u for u in users if is_on("new-search", u, 5)}
print("in both 5 percent groups, name of the flag in the hash:", len(a & b))
c = {u for u in users if is_on("", u, 5)}
d = {u for u in users if is_on("", u, 5)}
print("in both 5 percent groups, only the user in the hash   :", len(c & d))
