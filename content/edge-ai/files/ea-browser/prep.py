# 2.2 AI in the web browser: ONNX Runtime Web, WebGPU and WebNN
# Example "prep" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The live demo's pre processing in Python: a 16 by 16 drawing becomes the 8 by 8 grid of 0 to 1 values the model wants
import numpy as np

img = np.zeros((16, 16))                 # white paper is 0 here, ink is 1
img[2:14, 7:9] = 1.0                     # draw a "1": a thick vertical stroke
img[2:4, 5:7] = 1.0                      # and its little flag

small = img.reshape(8, 2, 8, 2).mean(axis=(1, 3))     # average each 2 by 2 block
pixels = np.clip(small * 1.6, 0, 1).astype(np.float32).reshape(1, 64)

for row in small:
    print(" ".join("#" if v > 0.5 else ("+" if v > 0 else ".") for v in row))
print("input tensor shape:", pixels.shape, " dtype:", pixels.dtype, " largest value:", pixels.max())
