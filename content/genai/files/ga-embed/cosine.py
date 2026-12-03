# 1.3 Embeddings: vectors that carry meaning
# Example "cosine" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Cosine similarity: how much two vectors point the same way (1 same, 0 unrelated, -1 opposite)
import numpy as np

v = {"cat": np.array([0.9, 0.3, 0.1]), "dog": np.array([0.85, 0.4, 0.05]),
     "car": np.array([0.1, 0.2, 0.95]), "kitten": np.array([1.8, 0.6, 0.2])}

def cosine(a, b):
    return float(a @ b / (np.linalg.norm(a) * np.linalg.norm(b)))

for other in ["dog", "car", "kitten"]:
    print(f"cos(cat, {other:6s}) = {cosine(v['cat'], v[other]):.3f}")
print("kitten is twice as long as cat but points the same way, so cosine is 1.0")
print("dot product cat.kitten =", round(float(v["cat"] @ v["kitten"]), 3), "(changes with length)")
