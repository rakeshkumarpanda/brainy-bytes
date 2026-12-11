# 1.1 Quantisation from first principles: scale, zero point and integer maths
# Example "affine" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Affine (asymmetric) quantisation of a few weights to unsigned 8 bit integers, and back
import numpy as np

x = np.array([-0.62, -0.10, 0.0, 0.31, 0.75, 1.20], dtype=np.float32)
qmin, qmax = 0, 255
lo, hi = min(x.min(), 0.0), max(x.max(), 0.0)          # the range must contain 0 so that 0 is exact
scale = (hi - lo) / (qmax - qmin)
zero_point = int(round(qmin - lo / scale))

q = np.clip(np.round(x / scale) + zero_point, qmin, qmax).astype(np.uint8)
back = scale * (q.astype(np.float32) - zero_point)
print("scale", round(float(scale), 6), " zero point", zero_point)
print("integers:", q)
print("back    :", np.round(back, 4))
print("error   :", np.round(back - x, 4), " largest", round(float(np.abs(back - x).max()), 4), "<= scale/2 =", round(float(scale / 2), 4))
