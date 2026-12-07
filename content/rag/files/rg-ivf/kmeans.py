# 1.2 IVF: search only the nearest clusters
# Example "kmeans" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# k-means in plain Python: the training step of an IVF index
import math, random

random.seed(1)
pts = [(random.gauss(cx, 0.6), random.gauss(cy, 0.6)) for cx, cy in [(2, 2), (8, 3), (5, 8)] for _ in range(20)]
centroids = random.sample(pts, 3)
for round_no in range(5):
    lists = {j: [] for j in range(3)}
    for p in pts:
        j = min(range(3), key=lambda j: math.dist(p, centroids[j]))
        lists[j].append(p)
    centroids = [(sum(x for x, _ in L) / len(L), sum(y for _, y in L) / len(L)) for L in lists.values()]
    print(f"round {round_no + 1}: list sizes {[len(L) for L in lists.values()]}")
print("centroids:", [(round(x, 2), round(y, 2)) for x, y in centroids])
