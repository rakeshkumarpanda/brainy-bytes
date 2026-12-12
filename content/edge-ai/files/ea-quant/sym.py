# 1.1 Quantisation from first principles: scale, zero point and integer maths
# Example "sym" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Symmetric quantisation to signed int8: zero point is 0, the scale comes from the largest absolute value
import numpy as np

rng = np.random.default_rng(0)
w = rng.normal(0, 0.05, size=1000).astype(np.float32)
for bits in (8, 6, 4, 2):
    qmax = 2 ** (bits - 1) - 1
    s = np.abs(w).max() / qmax
    wq = np.clip(np.round(w / s), -qmax, qmax) * s
    err = w - wq
    sqnr = 10 * np.log10((w ** 2).mean() / (err ** 2).mean())
    print(f"{bits} bits: {2 * qmax + 1:3d} levels, mean abs error {np.abs(err).mean():.5f}, SQNR {sqnr:5.1f} dB")
