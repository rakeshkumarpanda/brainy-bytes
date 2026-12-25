# 3.8 Sketches: Bloom, count-min and HyperLogLog
# Example "bloom" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import hashlib
import math

class Bloom:
    def __init__(self, keys, error):
        self.m = math.ceil(-keys * math.log(error) / math.log(2) ** 2)      # bits
        self.k = max(1, round(self.m / keys * math.log(2)))                 # hash functions
        self.bits = bytearray(self.m // 8 + 1)

    def places(self, key):
        d = hashlib.blake2b(key.encode(), digest_size=16).digest()
        a, b = int.from_bytes(d[:8], "big"), int.from_bytes(d[8:], "big") | 1
        return [(a + i * b) % self.m for i in range(self.k)]                # two hashes make as many as we need

    def add(self, key):
        for p in self.places(key):
            self.bits[p >> 3] |= 1 << (p & 7)

    def __contains__(self, key):
        return all(self.bits[p >> 3] >> (p & 7) & 1 for p in self.places(key))

N = 20_000
for error in (0.1, 0.01, 0.001):
    f = Bloom(N, error)
    for i in range(N):
        f.add(f"user{i}@example.com")
    forgotten = sum(f"user{i}@example.com" not in f for i in range(N))
    wrong = sum(f"stranger{i}@example.com" in f for i in range(N))
    full = sum(b.bit_count() for b in f.bits) / f.m
    print(f"wanted {error:6.1%}: {f.m / N:4.1f} bits a key, {f.k:2d} hashes, {len(f.bits) / 1000:4.1f} KB, "
          f"{full:.0%} full, forgotten {forgotten}, false alarms {wrong / N:.2%}")

f = Bloom(N, 0.01)                          # the same filter, and far more keys than planned
for n in range(1, 4 * N + 1):
    f.add(f"user{n}@example.com")
    if n % N == 0:
        wrong = sum(f"stranger{i}@example.com" in f for i in range(5000))
        print(f"{n:6,} keys in a filter for 20,000: false alarms {wrong / 5000:.1%}")
