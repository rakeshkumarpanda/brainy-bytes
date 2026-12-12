# 1.1 Quantisation from first principles: scale, zero point and integer maths
# Example "intmm" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Integer only inference: multiply int8 numbers, add in int32, then rescale once
import numpy as np

rng = np.random.default_rng(1)
x = rng.uniform(-1, 1, size=(1, 16)).astype(np.float32)
W = rng.uniform(-0.5, 0.5, size=(16, 4)).astype(np.float32)

sx, sw = np.abs(x).max() / 127, np.abs(W).max() / 127
xq = np.round(x / sx).astype(np.int8)
Wq = np.round(W / sw).astype(np.int8)
acc = xq.astype(np.int32) @ Wq.astype(np.int32)        # what the NPU does: int8 times int8, summed in int32
y_int = acc * (sx * sw)                                 # one rescale at the end
print("float result:", np.round(x @ W, 4))
print("int8 result: ", np.round(y_int, 4))
print("largest int32 sum:", int(np.abs(acc).max()), "(fits easily in 32 bits)")
