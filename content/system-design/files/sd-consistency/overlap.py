# 4.3 Consistency: what readers may expect
# Example "overlap" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three copies, W = 2, R = 2. Quorums overlap, and still a later reader can see an older value.
import random

def trial(repair, rnd):
    """The writer sends version 1 to all copies, and the messages arrive one by one. A reads, and then B reads."""
    arrives = [rnd.randint(1, 100) for _ in range(3)]
    def read(at, repaired=()):
        asked = rnd.sample(range(3), 2)
        got = [1 if arrives[c] <= at or c in repaired else 0 for c in asked]
        return asked, max(got)
    start = rnd.randint(1, 100)
    asked, a = read(start)
    fixed = asked if repair and a == 1 else ()      # A writes the newest value back before it answers
    _, b = read(start + 5, fixed)
    return a, b

for repair in (False, True):
    rnd = random.Random(1)
    seen = {}
    for _ in range(20_000):
        pair = trial(repair, rnd)
        seen[pair] = seen.get(pair, 0) + 1
    print("with repair:" if repair else "plain quorum:",
          ", ".join(f"A {a} then B {b}: {n}" for (a, b), n in sorted(seen.items())))
