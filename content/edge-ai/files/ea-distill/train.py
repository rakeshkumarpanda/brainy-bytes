# 2.1 Knowledge distillation: a big teacher trains a small student
# Example "train" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Distil a tiny student from a bigger teacher on a toy problem, with plain NumPy
import numpy as np

rng = np.random.default_rng(0)
X = rng.normal(size=(600, 2))
y = ((X[:, 0] ** 2 + X[:, 1] ** 2) > 1.2).astype(int)       # inside or outside a circle
Xtr, ytr, Xte, yte = X[:400], y[:400], X[400:], y[400:]

def feats(X):                                                 # the student only gets simple features
    return np.c_[X, X ** 2, np.ones(len(X))]

teacher_p = 1 / (1 + np.exp(-4 * ((Xtr ** 2).sum(1) - 1.2)))  # a strong teacher: smooth, confident probabilities

def train(targets, steps=1500, lr=0.5):
    w = np.zeros(5)
    F = feats(Xtr)
    for _ in range(steps):
        p = 1 / (1 + np.exp(-F @ w))
        w -= lr * F.T @ (p - targets) / len(F)
    return w

for name, t in [("hard labels only", ytr.astype(float)), ("teacher soft labels", teacher_p)]:
    w = train(t)
    acc = (((feats(Xte) @ w) > 0).astype(int) == yte).mean()
    print(f"student trained on {name:20s} test accuracy {acc:.3f}")
