# 2.1 Load balancers, proxies and gateways
# Program "modring.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 1,000 users are pinned to servers by a hash. Then a fifth server is added. How many users move?
import hashlib
from bisect import bisect

def h(text):
    return int(hashlib.sha256(text.encode()).hexdigest()[:8], 16)

users = [h("user-%d" % i) for i in range(1000)]

def by_modulo(n):
    return [u % n for u in users]

def by_ring(n, points):
    ring = sorted((h("server-%d-%d" % (s, p)), s) for s in range(n) for p in range(points))
    keys = [k for k, s in ring]
    return [ring[bisect(keys, u) % len(ring)][1] for u in users]

def report(name, before, after):
    moved = sum(a != b for a, b in zip(before, after))
    sizes = [after.count(s) for s in range(5)]
    print(f"{name:22s} moved {moved / len(users):4.0%}   users per server {sizes}")

report("hash modulo N", by_modulo(4), by_modulo(5))
report("ring, 1 point each", by_ring(4, 1), by_ring(5, 1))
report("ring, 100 points each", by_ring(4, 100), by_ring(5, 100))
