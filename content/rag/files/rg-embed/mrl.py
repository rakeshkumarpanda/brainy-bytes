# 2.1 Embeddings: turning meaning into numbers
# Example "mrl" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Matryoshka embeddings: keep only the first d numbers, renormalise, and ranking mostly survives
import numpy as np

rng = np.random.default_rng(7)
docs = rng.normal(size=(500, 256))
docs[:, :32] *= 4                            # like a Matryoshka model, the first numbers carry the most meaning
docs /= np.linalg.norm(docs, axis=1, keepdims=True)
query = docs[42] + 0.3 * rng.normal(size=256)

def top10(dim):
    d = docs[:, :dim] / np.linalg.norm(docs[:, :dim], axis=1, keepdims=True)
    q = query[:dim] / np.linalg.norm(query[:dim])
    return set(np.argsort(-(d @ q))[:10])

full = top10(256)
for dim in [256, 128, 64, 32, 16]:
    print(f"{dim:3d} dims: overlap with full top 10 = {len(top10(dim) & full)}/10, storage {dim * 4} bytes")
