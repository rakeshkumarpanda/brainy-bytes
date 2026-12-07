# 1.1 Exact nearest neighbour search: the baseline every index is measured against
# Example "brute" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Exact k nearest neighbours: measure the question against every stored vector
import math

store = {
    "p1": [1.0, 2.0], "p2": [4.0, 4.5], "p3": [5.5, 5.0], "p4": [9.0, 1.0],
    "p5": [4.8, 6.1], "p6": [2.0, 8.0], "p7": [6.0, 4.0],
}
q = [5.0, 5.0]
dists = sorted((math.dist(q, v), name) for name, v in store.items())
for d, name in dists[:3]:
    print(f"{name}: {d:.3f}")
print("distance checks:", len(store))
