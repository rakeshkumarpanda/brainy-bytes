# 3.8 Sketches: Bloom, count-min and HyperLogLog
# Example "cms" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import hashlib
import heapq
import math
import random
from collections import Counter

class CountMin:
    def __init__(self, share, chance):
        self.w = math.ceil(math.e / share)
        self.d = math.ceil(math.log(1 / chance))
        self.rows = [[0] * self.w for _ in range(self.d)]

    def places(self, key):
        d = hashlib.blake2b(key.encode(), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big") | 1
        return [(a + i * b) % self.w for i in range(self.d)]

    def add(self, key):
        """Count the key and return the new estimate."""
        places = self.places(key)
        for row, p in zip(self.rows, places):
            row[p] += 1
        return min(row[p] for row, p in zip(self.rows, places))

    def count(self, key):
        return min(row[p] for row, p in zip(self.rows, self.places(key)))

random.seed(11)
names = [f"video{i}" for i in range(50_000)]
stream = random.choices(names, weights=[1 / (i + 1) for i in range(50_000)], k=200_000)

sketch, truth, top = CountMin(share=0.001, chance=0.01), Counter(stream), {}
for key in stream:
    n = sketch.add(key)
    if key in top or len(top) < 10:
        top[key] = n
    elif n > min(top.values()):                 # push out the smallest of the ten
        del top[min(top, key=top.get)]
        top[key] = n

print(f"{sketch.d} rows of {sketch.w}: {sketch.d * sketch.w:,} counters for {len(truth):,} different videos")
for key, n in sorted(top.items(), key=lambda kv: -kv[1])[:5]:
    print(f"  {key:8s} sketch {n:6,}  truth {truth[key]:6,}")
real_top = {k for k, _ in truth.most_common(10)}
print("of the ten real favourites it found", len(real_top & top.keys()))
errors = [sketch.count(k) - c for k, c in truth.items()]
print(f"never too low: {min(errors) >= 0}, average surplus {sum(errors) / len(errors):.1f}, largest {max(errors)}")
print(f"promised: at most {0.001 * len(stream):.0f} too much in 99% of the cases. kept for {sum(e <= 200 for e in errors) / len(errors):.3%}")
rare = next(k for k in truth if truth[k] == 1)
print(f"a video that was seen once: the sketch says {sketch.count(rare)}")
