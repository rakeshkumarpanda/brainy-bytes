# 1.2 Post training quantisation: calibration, per channel scales and debugging
# Example "perchan" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Per tensor versus per channel scales for a weight matrix whose output channels have very different sizes
import numpy as np

rng = np.random.default_rng(1)
W = rng.normal(0, 1, size=(4, 64)) * np.array([[0.02], [0.05], [0.5], [2.0]])   # 4 output channels

def quant(w, s):
    return np.clip(np.round(w / s), -127, 127) * s

s_tensor = np.abs(W).max() / 127
e_tensor = np.abs(W - quant(W, s_tensor)).mean(axis=1)
s_chan = np.abs(W).max(axis=1, keepdims=True) / 127
e_chan = np.abs(W - quant(W, s_chan)).mean(axis=1)
for c in range(4):
    print(f"channel {c}: size {np.abs(W[c]).mean():.3f}   per tensor error {e_tensor[c]:.5f}   per channel error {e_chan[c]:.5f}")
