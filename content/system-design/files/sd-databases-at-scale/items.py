# 3.7 Databases at scale
# Example "items" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import math
import random
from bisect import bisect_left, insort

class Table:
    """Items live in partitions by pk and are sorted by sk inside a partition."""
    def __init__(self):
        self.parts = {}

    def put(self, pk, sk, **data):
        insort(self.parts.setdefault(pk, []), (sk, data), key=lambda item: item[0])

    def query(self, pk, prefix="", newest=False, limit=None):
        items = self.parts.get(pk, [])
        a = bisect_left(items, prefix, key=lambda item: item[0])
        b = bisect_left(items, prefix + "\uffff", key=lambda item: item[0])
        found = items[a:b][::-1] if newest else items[a:b]
        return found[:limit]

def size(items):
    return sum(len(sk) + sum(len(k) + len(str(v)) for k, v in data.items()) for sk, data in items)

def units(items):                       # strongly consistent: 4 KB for each unit, rounded up for the whole answer
    return math.ceil(size(items) / 4096)

random.seed(4)
shop = Table()
for c in range(2000):
    shop.put(f"CUSTOMER#{c}", "PROFILE", name=f"customer {c}", city="Pune")
    for n in range(30):
        day = f"2026-{random.randint(1, 12):02d}-{random.randint(1, 28):02d}"
        shop.put(f"CUSTOMER#{c}", f"ORDER#{day}#{n:04d}", status=random.choice(["paid", "paid", "paid", "open"]), text="x" * 350)

profile = shop.query("CUSTOMER#42", "PROFILE")
latest = shop.query("CUSTOMER#42", "ORDER#", newest=True, limit=10)
march = shop.query("CUSTOMER#42", "ORDER#2026-03")
everything = shop.query("CUSTOMER#42")
for what, items in (("the profile", profile), ("the ten newest orders", latest), ("orders of March", march), ("profile and all orders", everything)):
    print(f"{what:24s} {len(items):3d} items {size(items):6d} bytes {units(items)} read units")

# a question that nobody planned for: all open orders of the whole shop
seen = [item for part in shop.parts.values() for item in part]
open_ones = [item for item in seen if item[1].get("status") == "open"]
print(f"all open orders: {len(open_ones):,} found, {len(seen):,} items read, {units(seen):,} read units")

# the same question with one more item for each open order, in partitions of its own, one for each month
for pk, part in list(shop.parts.items()):
    for sk, data in part:
        if data.get("status") == "open":
            shop.put("OPEN#" + sk[6:13], sk[14:] + pk, customer=pk)
june = shop.query("OPEN#2026-06")
print(f"open orders of June: {len(june)} items, {units(june)} read units")
