# 2.2 Benchmarks: recall, speed and cost
# Example "pareto" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Keep only the settings no other setting beats on both recall and speed (the Pareto front)
runs = [  # (setting, recall@10, queries per second) from a benchmark run
    ("hnsw m16 ef20", 0.86, 2900), ("hnsw m16 ef40", 0.93, 2100), ("hnsw m16 ef100", 0.98, 1100),
    ("hnsw m32 ef40", 0.95, 1700), ("ivf probes5", 0.81, 2400), ("ivf probes20", 0.94, 900),
    ("ivf probes50", 0.98, 420), ("exact scan", 1.00, 35),
]
front = [r for r in runs if not any(o[1] >= r[1] and o[2] >= r[2] and o != r for o in runs)]
for name, rec, qps in sorted(front, key=lambda r: r[1]):
    print(f"{name:15s} recall {rec:.2f}  {qps:5d} QPS")

target = 0.95
best = max((r for r in front if r[1] >= target), key=lambda r: r[2])
print("fastest setting with recall >=", target, "->", best[0])
