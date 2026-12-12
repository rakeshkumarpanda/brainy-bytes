# 1.1 pgvector: vectors inside PostgreSQL
# Example "centroid" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What SELECT AVG(embedding) computes: the mean of each position. Normalise it before cosine search.
import math

rows = {"refunds": [[0.9, 0.1, 0.0], [0.8, 0.3, 0.1]], "delivery": [[0.1, 0.9, 0.2], [0.0, 0.8, 0.4]]}
for cat, vecs in rows.items():
    mean = [sum(col) / len(vecs) for col in zip(*vecs)]
    n = math.sqrt(sum(x * x for x in mean))
    print(cat, "avg", [round(x, 3) for x in mean], "normalised", [round(x / n, 3) for x in mean])
