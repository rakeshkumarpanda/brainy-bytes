# 1.1 Vector databases: search by meaning at scale
# Example "exact" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Exact (brute force) vector search: compare the query with every stored vector
import math

def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))

store = {                       # tiny made up 4 number embeddings
    "refund policy":     [0.9, 0.1, 0.0, 0.2],
    "shipping times":    [0.1, 0.9, 0.1, 0.0],
    "return a product":  [0.8, 0.2, 0.1, 0.3],
    "office address":    [0.0, 0.1, 0.9, 0.1],
}
query = [0.85, 0.15, 0.05, 0.25]          # "how do I get my money back?"

scores = sorted(((cosine(query, v), name) for name, v in store.items()), reverse=True)
for s, name in scores:
    print(f"{s:.3f}  {name}")
print("top 2:", [name for _, name in scores[:2]])
