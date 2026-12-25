# 5.4 Batch and stream processing
# Example "joins" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import random
import zlib

rng = random.Random(3)
MACHINES = 4
shops = {f"s{n}": f"city {n % 5}" for n in range(100)}                        # a small table, 100 rows
sales = [(f"s{rng.randrange(100)}", 10) for _ in range(20_000)]               # a large one
skewed = [("s7", 10) if rng.random() < 0.5 else row for row in sales]         # half of all sales in one shop


def home_of(key):
    return zlib.crc32(key.encode()) % MACHINES


def shuffle_join(rows):
    """Send both tables over the network, so that equal keys meet on one machine."""
    load = [0] * MACHINES
    moved = 0
    for i, (shop, _) in enumerate(rows):
        target = home_of(shop)
        moved += target != i % MACHINES                     # row i lies on machine i % 4 at the start
        load[target] += 1
    return moved, load


def broadcast_join(rows):
    """Leave the large table where it is and copy the small one to every machine."""
    load = [len(rows) // MACHINES] * MACHINES
    return len(shops) * MACHINES, load


def salted_join(rows, hot, pieces):
    """Cut the hot key into pieces: s7#0, s7#1 and so on. The other table is copied for each piece."""
    load = [0] * MACHINES
    for i, (shop, _) in enumerate(rows):
        key = f"{shop}#{i % pieces}" if shop == hot else shop
        load[home_of(key)] += 1
    return load


for name, rows in (("even", sales), ("skewed", skewed)):
    moved, load = shuffle_join(rows)
    print(f"{name:7s} shuffle:   {moved:6d} rows moved, load {load}, slowest {max(load)}")
    moved, load = broadcast_join(rows)
    print(f"{name:7s} broadcast: {moved:6d} rows moved, load {load}, slowest {max(load)}")
load = salted_join(skewed, "s7", 8)
print(f"skewed  salted:                       load {load}, slowest {max(load)}")
