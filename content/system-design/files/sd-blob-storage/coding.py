# 2.4 Object and blob storage
# Program "coding.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Erasure coding with numbers you can follow: 4 pieces of data, 2 extra pieces, and any 4 of the 6 are enough.
from itertools import combinations

P = 257                                                     # all sums are taken modulo this prime
K, N = 4, 6


def at(points, x):
    # The one curve of degree K-1 through K points, read off at position x (Lagrange).
    total = 0
    for xi, yi in points:
        top = bottom = 1
        for xj, _ in points:
            if xj != xi:
                top = top * (x - xj) % P
                bottom = bottom * (xi - xj) % P
        total += yi * top * pow(bottom, -1, P)
    return total % P


def encode(data):
    points = list(enumerate(data))                          # positions 0 to 3 carry the data itself
    return data + [at(points, x) for x in range(K, N)]


def repair(pieces):
    alive = [(x, y) for x, y in enumerate(pieces) if y is not None][:K]
    if len(alive) < K:
        return None
    return [at(alive, x) for x in range(N)]


text = b"photo-01"
rows = [encode(list(text[i:i + K])) for i in range(0, len(text), K)]
for r in rows:
    print("data", r[:K], " extra", r[K:])
broken = [None if i in (1, 4) else y for i, y in enumerate(rows[0])]
print("machines 1 and 4 are gone:", broken)
print("repaired:                 ", repair(broken))
for lost in (1, 2, 3):
    ways = list(combinations(range(N), lost))
    good = sum(all(repair([None if i in w else y for i, y in enumerate(r)]) == r for r in rows) for w in ways)
    print(f"{lost} machines lost: {good} of {len(ways)} cases repaired")
print(f"space: {N / K} times the data, three copies need 3.0 times")
