# 3.5 Replication
# Example "quorum" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

from itertools import combinations

def groups(n, w, r):
    """How many pairs of a write group and a read group have no member in common?"""
    apart = total = 0
    for wrote in combinations(range(n), w):
        for asked in combinations(range(n), r):
            total += 1
            if not set(wrote) & set(asked):
                apart += 1
    return apart, total

print(" N W R   pairs without a common copy   down copies that writing / reading survives")
for n, w, r in [(3, 1, 1), (3, 2, 1), (3, 2, 2), (3, 3, 1), (5, 3, 2), (5, 3, 3)]:
    apart, total = groups(n, w, r)
    print(f" {n} {w} {r}   {apart:3d} of {total:3d} = {apart / total:4.0%}                {n - w} / {n - r}")

# a majority read when the write reached only one copy before the writer crashed
print()
versions = [2, 1, 1]
for asked in combinations(range(3), 2):
    print("asked copies", [i + 1 for i in asked], "-> version", max(versions[i] for i in asked))
