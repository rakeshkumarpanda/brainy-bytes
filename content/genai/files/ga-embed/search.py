# 1.3 Embeddings: vectors that carry meaning
# Example "search" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Semantic search in five lines: embed, compare by cosine, sort (made up 4 number sentence vectors)
import numpy as np

docs = {
    "How do I reset my password?":          [0.9, 0.1, 0.0, 0.2],
    "Steps to change your login password":  [0.85, 0.15, 0.05, 0.3],
    "Our office opening hours":             [0.05, 0.9, 0.1, 0.0],
    "Refund policy for damaged items":      [0.1, 0.1, 0.9, 0.1],
}
query = np.array([0.88, 0.12, 0.02, 0.25])         # "forgot my password"
M = np.array(list(docs.values()))
M = M / np.linalg.norm(M, axis=1, keepdims=True)   # normalise once, then cosine is a plain dot product
q = query / np.linalg.norm(query)
scores = M @ q
for i in np.argsort(-scores):
    print(f"{scores[i]:.3f}  {list(docs)[i]}")
