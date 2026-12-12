# 1.1 Efficient networks: MobileNet, EfficientNet and depthwise separable convolutions
# Example "dw" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# A depthwise separable convolution written out in NumPy, on a tiny 5x5 picture with 2 channels
import numpy as np

rng = np.random.default_rng(0)
x = rng.integers(0, 4, size=(2, 5, 5)).astype(float)     # channels, height, width
dw = rng.integers(-1, 2, size=(2, 3, 3)).astype(float)   # one 3x3 filter per channel
pw = np.array([[1.0, -1.0], [0.5, 0.5], [2.0, 0.0]])     # 1x1 mixing: 3 outputs from 2 channels

def depthwise(x, f):
    C, H, W = x.shape
    out = np.zeros((C, H - 2, W - 2))
    for c in range(C):
        for i in range(H - 2):
            for j in range(W - 2):
                out[c, i, j] = (x[c, i:i + 3, j:j + 3] * f[c]).sum()
    return out

d = depthwise(x, dw)
y = np.einsum("oc,chw->ohw", pw, d)            # the pointwise step mixes the channels at every pixel
print("after depthwise:", d.shape, " after pointwise:", y.shape)
print(y[0])
