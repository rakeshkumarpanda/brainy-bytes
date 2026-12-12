# 1.2 Federated learning: training across devices without collecting data
# Example "fedavg" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Federated averaging: five phones each train on their own data, the server averages the weights by data size
import numpy as np

rng = np.random.default_rng(0)
true_w = np.array([2.0, -1.0])
clients = []
for k in range(5):                                       # each phone has its own small, different data
    n = int(rng.integers(20, 120))
    X = rng.normal(loc=k * 0.4, size=(n, 2))
    y = X @ true_w + rng.normal(0, 0.1, n)
    clients.append((X, y))

def local_train(w, X, y, epochs=5, lr=0.05):
    for _ in range(epochs):
        w = w - lr * 2 * X.T @ (X @ w - y) / len(y)        # plain gradient descent on the phone
    return w

w = np.zeros(2)
for rnd in range(1, 6):
    updates = [(local_train(w.copy(), X, y), len(y)) for X, y in clients]
    total = sum(n for _, n in updates)
    w = sum(wk * n for wk, n in updates) / total          # the server only sees weights, never X or y
    print(f"round {rnd}: global weights {w.round(3)}, distance to the truth {np.linalg.norm(w - true_w):.4f}")
