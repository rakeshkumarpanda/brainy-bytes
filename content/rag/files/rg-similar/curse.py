# 2.2 Similarity and distance: cosine, dot product, Euclidean and Hamming
# Example "curse" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# In very high dimensions random vectors are all nearly the same distance apart, so structure matters
import numpy as np

rng = np.random.default_rng(1)
for dim in [2, 10, 100, 1000]:
    pts = rng.random((300, dim))
    d = np.linalg.norm(pts[1:] - pts[0], axis=1)
    print(f"{dim:5d} dims: nearest {d.min():6.2f}  farthest {d.max():6.2f}  ratio {d.max() / d.min():5.2f}")
