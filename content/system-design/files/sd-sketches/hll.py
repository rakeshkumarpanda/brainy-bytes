# 3.8 Sketches: Bloom, count-min and HyperLogLog
# Example "hll" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import hashlib
import math

class HyperLogLog:
    def __init__(self, bits):
        self.b, self.m = bits, 1 << bits
        self.reg = bytearray(self.m)

    def add(self, item):
        h = int.from_bytes(hashlib.blake2b(item.encode(), digest_size=8).digest(), "big")
        i = h >> (64 - self.b)                          # the first b bits choose the register
        rest = h & ((1 << (64 - self.b)) - 1)
        rank = 64 - self.b - rest.bit_length() + 1      # place of the first 1 in the rest
        self.reg[i] = max(self.reg[i], rank)

    def count(self):
        a = 0.7213 / (1 + 1.079 / self.m)
        e = a * self.m ** 2 / sum(2.0 ** -r for r in self.reg)
        empty = self.reg.count(0)
        return round(self.m * math.log(self.m / empty)) if e <= 2.5 * self.m and empty else round(e)

    def merge(self, other):
        both = HyperLogLog(self.b)
        both.reg = bytearray(map(max, self.reg, other.reg))
        return both

for bits in (7, 11, 14):
    h, line = HyperLogLog(bits), []
    done = 0
    for n in (100, 1_000, 10_000, 100_000):
        for i in range(done, n):
            h.add(f"visitor{i}")
        done = n
        line.append(f"{(h.count() - n) / n:+7.2%}")
    print(f"{h.m:6,} registers, normal error {1.04 / math.sqrt(h.m):5.2%}:  off by", " ".join(line))

monday, tuesday = HyperLogLog(11), HyperLogLog(11)
for i in range(30_000):
    monday.add(f"visitor{i}")
    tuesday.add(f"visitor{i + 20_000}")                 # 10,000 came on both days
print("monday", monday.count(), " tuesday", tuesday.count(), " both days together", monday.merge(tuesday).count(), "(truth 50000)")
for i in range(30_000):
    monday.add(f"visitor{i}")
print("all of monday's visitors once more:", monday.count())
