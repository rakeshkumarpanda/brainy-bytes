# 2.1 Embeddings: turning meaning into numbers
# Example "match" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# "money back" shares no word with "refund policy", yet their vectors point the same way
import math

def cosine(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))

pages = {"refund policy": [0.55, 0.1, 0.15], "shipping times": [0.0, 0.9, 0.05], "damaged items": [0.1, 0.05, 0.9]}
query = [0.6, 0.05, 0.0]            # the toy embedding of "money back"
for title, vec in sorted(pages.items(), key=lambda kv: -cosine(query, kv[1])):
    print(f"{cosine(query, vec):.3f}  {title}")
