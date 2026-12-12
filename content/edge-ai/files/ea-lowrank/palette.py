# 2.3 Low rank, weight sharing and palettisation: the rest of the toolbox
# Example "palette" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Palettisation (weight sharing): cluster the weights into 2^n values and store an n bit index per weight
import numpy as np

rng = np.random.default_rng(1)
w = rng.normal(0, 0.05, 4096)

def kmeans_1d(x, k, iters=20):
    c = np.quantile(x, np.linspace(0, 1, k))          # start the centres spread over the data
    for _ in range(iters):
        idx = np.abs(x[:, None] - c[None, :]).argmin(1)
        c = np.array([x[idx == j].mean() if np.any(idx == j) else c[j] for j in range(k)])
    return c, idx

for bits in (2, 3, 4):
    c, idx = kmeans_1d(w, 2 ** bits)
    err = np.abs(w - c[idx]).mean()
    size = len(w) * bits / 8 + len(c) * 2               # indices plus a float16 lookup table
    print(f"{bits} bit palette: {2 ** bits:2d} shared values, mean error {err:.5f}, {size:.0f} bytes instead of {len(w) * 2} in float16")
