# 2.3 Low rank, weight sharing and palettisation: the rest of the toolbox
# Example "svd" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Truncated SVD: replace a 256x256 weight matrix by two thin matrices of rank r
import numpy as np

rng = np.random.default_rng(0)
U0 = rng.normal(size=(256, 20)); V0 = rng.normal(size=(20, 256))
W = U0 @ V0 / 20 + rng.normal(0, 0.05, size=(256, 256))     # mostly low rank plus a little noise, like many trained layers

U, S, Vt = np.linalg.svd(W, full_matrices=False)
energy = np.cumsum(S ** 2) / (S ** 2).sum()
for r in (5, 10, 20, 40, 80):
    A = U[:, :r] * S[:r]               # 256 x r
    B = Vt[:r]                         # r x 256
    err = np.linalg.norm(W - A @ B) / np.linalg.norm(W)
    params = A.size + B.size
    print(f"rank {r:3d}: params {params:6d} ({params / W.size:5.1%} of dense)  energy kept {energy[r - 1]:.3f}  error {err:.3f}")
