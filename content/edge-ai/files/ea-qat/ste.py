# 1.3 Quantisation aware training: teaching a model to live with fewer bits
# Example "ste" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The straight through estimator: round() has zero gradient almost everywhere, so we pretend it is the identity
import numpy as np

x = np.linspace(-0.25, 0.25, 6)
s = 0.1
forward = np.round(x / s) * s
true_grad = np.zeros_like(x)                                         # the real slope of a staircase: flat
ste_grad = ((x / s > -7) & (x / s < 7)).astype(float)               # STE: slope 1 inside the range, 0 outside
for a, f, t, g in zip(x, forward, true_grad, ste_grad):
    print(f"x={a:+.2f}  rounded={f:+.2f}  true slope={t:.0f}  STE slope={g:.0f}")
