# 2.1 Embeddings: turning meaning into numbers
# Example "mrl" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Matryoshka embeddings: keep only the first d numbers, renormalise, and ranking mostly survives
import numpy as np

rng = np.random.default_rng(7)
weight = 1 / (1 + np.arange(256) / 16)       # like a Matryoshka model: the first numbers carry the most meaning
docs = rng.normal(size=(500, 256)) * weight
docs /= np.linalg.norm(docs, axis=1, keepdims=True)
noise = rng.normal(size=256) * weight
query = docs[42] + 0.5 * noise / np.linalg.norm(noise)     # a question close to document 42

def top10(dim):
    d = docs[:, :dim] / np.linalg.norm(docs[:, :dim], axis=1, keepdims=True)
    q = query[:dim] / np.linalg.norm(query[:dim])
    return [int(i) for i in np.argsort(-(d @ q))[:10]]

full = top10(256)
for dim in [256, 128, 64, 32, 16, 8]:
    got = top10(dim)
    print(f"{dim:3d} dims, {dim * 4:4d} bytes: best = document {got[0]}, {len(set(got) & set(full))} of the full top 10 found")
