# 2.1 TinyML: neural networks on microcontrollers
# Example "intmath" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Integer only inference: int8 inputs and weights, int32 sums, then a fixed point multiplier back to int8
import numpy as np

x = np.array([12, -5, 30, 7], dtype=np.int8)                 # quantised input, scale 0.05
w = np.array([[3, -2, 5, 1], [-4, 6, 2, 0]], dtype=np.int8)   # quantised weights, scale 0.02
s_x, s_w, s_y = 0.05, 0.02, 0.1                               # output scale chosen by calibration

acc = w.astype(np.int32) @ x.astype(np.int32)                # int32 accumulators, no floats
M = s_x * s_w / s_y                                          # the real multiplier, 0.01
shift = 0
while M < 0.5:                                               # write M as M0 x 2^-shift with M0 in [0.5, 1)
    M *= 2; shift += 1
M0 = int(round(M * 2 ** 31))                                 # M0 as a 31 bit integer
half = 1 << (30 + shift)                                     # added first, so that the shift rounds instead of cutting off
y = np.clip((acc.astype(np.int64) * M0 + half) >> (31 + shift), -128, 127).astype(np.int8)
print("int32 sums:", acc, " multiplier:", M0, "x 2^-", 31 + shift)
print("int8 output:", y, " means", y * s_y)
print("float check:", (w * s_w) @ (x * s_x))
