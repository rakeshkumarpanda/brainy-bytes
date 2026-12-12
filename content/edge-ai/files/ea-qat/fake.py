# 1.3 Quantisation aware training: teaching a model to live with fewer bits
# Example "fake" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Fake quantisation: quantise and dequantise in the forward pass, so training "feels" the rounding
import numpy as np

def fake_quant(x, s, bits=4):
    qmax = 2 ** (bits - 1) - 1
    return np.clip(np.round(x / s), -qmax, qmax) * s

w = np.array([0.31, -0.07, 0.52, 0.18])
print("weights      :", w)
print("4 bit (s=0.1):", fake_quant(w, 0.1))
print("still floats, but only on the grid: the next layer sees exactly what the device will compute")
