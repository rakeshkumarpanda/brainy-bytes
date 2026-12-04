# 2.1 Workload models: users, mix, pacing and arrivals
# Example "logs" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Build a workload model from an access log: the mix of pages and the busiest minute
from collections import Counter
log = """10:00:01 GET /
10:00:01 GET /api/products?q=bag
10:00:02 GET /api/products/3
10:00:02 GET /
10:00:03 POST /api/cart
10:00:40 GET /api/products?q=pen
10:00:59 GET /
10:01:05 GET /api/products/1
10:01:20 POST /api/orders
10:01:30 GET /""".split("\n")
pages = Counter()
per_minute = Counter()
for line in log:
    time, method, path = line.split()
    name = path.split("?")[0]
    pages[f"{method} {name}"] += 1
    per_minute[time[:5]] += 1
total = sum(pages.values())
for page, n in pages.most_common():
    print(f"{page:<24} {n:>2}  {100 * n / total:5.1f}%")
busiest, count = per_minute.most_common(1)[0]
print("busiest minute:", busiest, "with", count, "requests =", round(count / 60, 2), "per second")
