# 2.2 Similarity and distance: cosine, dot product, Euclidean and Hamming
# Example "four" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Four ways to measure how close two vectors are
import math

def dot(a, b):       return sum(x * y for x, y in zip(a, b))
def length(a):       return math.sqrt(dot(a, a))
def cosine(a, b):    return dot(a, b) / (length(a) * length(b))
def euclid(a, b):    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))
def manhattan(a, b): return sum(abs(x - y) for x, y in zip(a, b))

q = [3, 1]
pages = {"A": [2, 2], "B": [3, -1], "C": [6, 2]}
print("page  cosine   dot  euclid  manhattan")
for name, v in pages.items():
    print(f"{name:4s}  {cosine(q, v):6.3f}  {dot(q, v):4.0f}  {euclid(q, v):6.3f}  {manhattan(q, v):6.0f}")
