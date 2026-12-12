# 2.3 Filtered search: nearest, but only these
# Example "post" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Post filtering: take ef candidates from the index, then drop rows that fail the filter
import random

random.seed(2)
rows = [{"id": i, "cat": random.choices(["shoes", "shirts", "hats"], [45, 45, 10])[0], "dist": random.random()} for i in range(5000)]
by_dist = sorted(rows, key=lambda r: r["dist"])            # what an index would hand over, nearest first

def post_filter(cat, ef, k):
    return [r["id"] for r in by_dist[:ef] if r["cat"] == cat][:k]

def iterative(cat, ef, k, max_scan=20000):
    got, scanned = [], 0
    while len(got) < k and scanned < min(max_scan, len(by_dist)):
        batch = by_dist[scanned:scanned + ef]
        scanned += len(batch)
        got += [r["id"] for r in batch if r["cat"] == cat]
    return got[:k], scanned

for cat in ["shoes", "hats"]:
    print(f"{cat:6s} post filter, ef 40: {len(post_filter(cat, 40, 10))} of 10 rows")
    found, scanned = iterative(cat, 40, 10)
    print(f"{cat:6s} iterative scan:     {len(found)} of 10 rows after {scanned} candidates")
