# 1.3 Quantisation aware training: teaching a model to live with fewer bits
# Example "qat" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Train a tiny linear model with 2 bit weights, with and without QAT, and compare
import numpy as np

rng = np.random.default_rng(0)
base = rng.normal(size=(500, 2))
X = np.column_stack([base[:, 0], base[:, 0] + rng.normal(0, 0.1, 500), base[:, 1]])   # inputs 1 and 2 are almost the same
w_true = np.array([0.14, 0.14, 0.3])
y = X @ w_true + rng.normal(0, 0.02, 500)

def q(w, s=0.3):                               # 2 bits: only the levels -s, 0, +s
    return np.clip(np.round(w / s), -1, 1) * s

def loss(w):
    return ((X @ w - y) ** 2).mean()

def train(qat, steps=300, lr=0.05):
    w = np.zeros(3)
    best = w
    for _ in range(steps):
        used = q(w) if qat else w              # QAT: the forward pass uses the rounded weights
        w = w - lr * X.T @ (X @ used - y) / len(X)     # straight through: the gradient moves the hidden float weights
        if loss(q(w)) < loss(q(best)):         # keep the hidden weights that work best after rounding
            best = w
    return best if qat else w

for name, flag in [("float training, then round (PTQ)", False), ("quantisation aware training", True)]:
    w = train(flag)
    print(f"{name:34s} hidden {np.round(w, 3)}  used {q(w)}  error {loss(q(w)):.4f}")
