# 2.2 Similarity and distance: cosine, dot product, Euclidean and Hamming
# Example "unit" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# For vectors of length 1, cosine, dot product and Euclidean distance all give the same order
import math

def normalise(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]

q = normalise([3, 1])
pages = {name: normalise(v) for name, v in {"A": [2, 2], "B": [3, -1], "C": [6, 2]}.items()}
for name, v in pages.items():
    d = sum(x * y for x, y in zip(q, v))
    e = math.dist(q, v)
    print(f"{name}: dot = cosine = {d:.4f}   euclid = {e:.4f}   check 2 - 2*cos = {2 - 2 * d:.4f} = euclid^2 = {e * e:.4f}")
