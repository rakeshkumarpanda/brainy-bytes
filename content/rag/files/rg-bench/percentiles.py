# 2.2 Benchmarks: recall, speed and cost
# Example "percentiles" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Why the average hides slow queries: look at p50, p95 and p99
import random, statistics

random.seed(4)
lat = [random.lognormvariate(1.6, 0.35) for _ in range(990)]   # most queries take about 5 ms
lat += [random.uniform(60, 120) for _ in range(10)]             # 1 in 100 hits a cold cache

def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1)]   # nearest rank

print(f"mean {statistics.mean(lat):6.1f} ms")
for p in (50, 95, 99, 99.9):
    print(f"p{p:<4} {pct(lat, p):6.1f} ms")
print("slowest", round(max(lat), 1), "ms")
