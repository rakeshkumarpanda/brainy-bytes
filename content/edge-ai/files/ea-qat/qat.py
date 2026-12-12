# 1.3 Quantisation aware training: teaching a model to live with fewer bits
# Example "qat" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Train a tiny linear model with 2 bit weights, with and without QAT, and compare
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(500, 4))
w_true = np.array([0.9, -0.4, 0.25, 0.6])
y = X @ w_true + rng.normal(0, 0.05, 500)

def q(w, s=0.3, bits=2):                       # 2 bits: only the levels -s, 0, +s
    qmax = 2 ** (bits - 1) - 1
    return np.clip(np.round(w / s), -qmax, qmax) * s

def train(qat, steps=300, lr=0.05):
    w = np.zeros(4)
    for _ in range(steps):
        wf = q(w) if qat else w                 # QAT: the forward pass uses the quantised weights
        grad = X.T @ (X @ wf - y) / len(X)      # STE: use this gradient for the float weights
        w -= lr * grad
    return w

for name, flag in [("float training, then quantise (PTQ)", False), ("quantisation aware training", True)]:
    w = train(flag)
    mse = ((X @ q(w) - y) ** 2).mean()
    print(f"{name:38s} 2 bit weights {q(w)}  error {mse:.4f}")
