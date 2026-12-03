# 1.1 Vector databases: search by meaning at scale
# Example "norm" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Normalise vectors to length 1 once, and cosine similarity becomes a plain dot product (faster)
import math

def normalise(v):
    n = math.sqrt(sum(x * x for x in v))
    return [x / n for x in v]

a, b = [3.0, 4.0], [6.0, 8.0]           # same direction, different lengths
na, nb = normalise(a), normalise(b)
print("normalised a:", na, " length", round(math.sqrt(sum(x * x for x in na)), 6))
print("dot of normalised vectors:", round(sum(x * y for x, y in zip(na, nb)), 6), "= cosine similarity")
print("euclidean distance between them:", round(math.dist(na, nb), 6))
