# 2.2 Pruning and sparsity: removing what the model does not need
# Example "magnitude" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Magnitude pruning: set the smallest weights to zero and see how much of the layer's output survives
import numpy as np

rng = np.random.default_rng(0)
W = rng.laplace(0, 0.05, size=(64, 64))            # trained weights are often peaked around 0
x = rng.normal(size=(256, 64))
y = x @ W.T

for sparsity in (0.5, 0.7, 0.9, 0.97):
    cut = np.quantile(np.abs(W), sparsity)
    Wp = np.where(np.abs(W) > cut, W, 0.0)
    rel = np.linalg.norm(y - x @ Wp.T) / np.linalg.norm(y)
    print(f"{sparsity:.0%} of weights removed -> relative output error {rel:.3f}")
