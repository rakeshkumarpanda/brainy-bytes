# 3.6 Partitioning and sharding
# Program "ring.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

import hashlib
from bisect import bisect_right
from collections import Counter

SIZE = 2 ** 32

def h(text):
    return int(hashlib.md5(text.encode()).hexdigest(), 16) % SIZE

class Ring:
    def __init__(self, nodes, points):
        self.ring = sorted((h(f"{n}/{i}"), n) for n in nodes for i in range(points))
        self.places = [p for p, _ in self.ring]

    def owners(self, key, copies=1):
        """Walk clockwise from the key and take the first different machines."""
        i, found = bisect_right(self.places, h(key)), []
        while len(found) < copies:
            node = self.ring[i % len(self.ring)][1]
            if node not in found:
                found.append(node)
            i += 1
        return found

keys = [f"user:{i}" for i in range(20_000)]
old, new = ["n1", "n2", "n3", "n4", "n5"], ["n1", "n2", "n3", "n4", "n5", "n6"]
moved = sum(h(k) % 5 != h(k) % 6 for k in keys)
print(f"hash modulo:      {moved / len(keys):6.1%} of the keys move")
for points in (1, 16, 256):
    a, b = Ring(old, points), Ring(new, points)
    before = {k: a.owners(k)[0] for k in keys}
    after = {k: b.owners(k)[0] for k in keys}
    gone = [k for k in keys if before[k] != after[k]]
    load = Counter(before.values())
    print(f"{points:3d} points each:  {len(gone) / len(keys):6.1%} move, all of them to n6: {all(after[k] == 'n6' for k in gone)},",
          f"fullest / average = {max(load.values()) / (len(keys) / 5):.2f},", f"given by {len({before[k] for k in gone})} machines")

ring = Ring(old, 256)
print("three copies of user:7 are on", ring.owners("user:7", 3))
without = Ring([n for n in old if n != "n2"], 256)
heirs = Counter(without.owners(k)[0] for k in keys if ring.owners(k)[0] == "n2")
print("n2 fails, its keys go to", dict(sorted(heirs.items())))
