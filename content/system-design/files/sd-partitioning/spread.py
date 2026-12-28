# 3.6 Partitioning and sharding
# Example "spread" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import hashlib

def h(text):                                   # the same text gives the same number on every machine
    return int(hashlib.md5(text.encode()).hexdigest(), 16)

def show(title, counts):
    print(f"{title:34s}", " ".join(f"{c:5d}" for c in counts))

# 9,000 orders of one busy hour, 9 to 10 o'clock on 24 December, and four machines
orders = [f"2026-12-24 09:{m:02d}:{s:02d} #{n}" for m in range(60) for s in range(60) for n in range(5 if s % 2 else 0)]
days = ["2026-12-22", "2026-12-23", "2026-12-24"]              # machine 0 below the first border, and so on

by_range, by_hash = [0] * 4, [0] * 4
for key in orders:
    by_range[sum(key >= d for d in days)] += 1
    by_hash[h(key) % 4] += 1
print(f"{len(orders):,} orders of one hour")
show("ranges of the date", by_range)
show("hash of the whole key", by_hash)

# a report for one minute: which machines must be asked?
minute = [k for k in orders if k.startswith("2026-12-24 09:30")]
print("one minute has", len(minute), "orders")
print("  ranges: machines", sorted({sum(k >= d for d in days) for k in minute}))
print("  hash:   machines", sorted({h(k) % 4 for k in minute}))

# both at once: the hash of the shop chooses the machine, inside it the rows are sorted by time
shops = {f"shop-{i % 40}": h(f"shop-{i % 40}") % 4 for i in range(40)}
load = [0] * 4
for i, key in enumerate(orders):
    load[shops[f"shop-{i % 40}"]] += 1
show("hash of the shop, then the time", load)
print("one minute of shop-7: machines", [shops["shop-7"]])
