# 1.1 Exact nearest neighbour search: the baseline every index is measured against
# Example "heap" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Keep only the best k while scanning, with a heap. Memory stays at k items however many vectors there are.
import heapq, math, random

random.seed(3)
vectors = [[random.random() for _ in range(8)] for _ in range(10_000)]
q = [0.5] * 8
best = heapq.nsmallest(5, range(len(vectors)), key=lambda i: math.dist(q, vectors[i]))
print("nearest 5 ids:", best)
print("checked", len(vectors), "vectors, kept 5")
