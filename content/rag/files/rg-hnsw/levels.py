# 1.3 HNSW: graph search with motorways and side streets
# Example "levels" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How HNSW picks a level for each new vector: most stay on layer 0, few climb higher
import math, random

random.seed(5)
M = 16
mL = 1 / math.log(M)                         # the normalisation factor from the HNSW paper
counts = {}
for _ in range(100_000):
    level = int(-math.log(random.random()) * mL)
    counts[level] = counts.get(level, 0) + 1
for level in sorted(counts):
    print(f"layer {level}: {counts[level]:6d} vectors reach it as their top layer")
print("expected share above layer 0 is about 1 / M =", round(1 / M, 4))
