# 2.2 Pruning and sparsity: removing what the model does not need
# Example "wanda" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Wanda for LLMs: score each weight by |weight| x size of its input activation, prune the lowest per output row
import numpy as np

rng = np.random.default_rng(2)
W = rng.normal(0, 0.05, size=(6, 8))
X = rng.normal(0, 1, size=(200, 8))
X[:, 5] *= 10                                         # input feature 5 is large, so its weights matter more
act = np.linalg.norm(X, axis=0)

def prune(score, keep=0.5):
    Wp = W.copy()
    for r in range(W.shape[0]):
        k = int(W.shape[1] * (1 - keep))
        Wp[r, np.argsort(score[r])[:k]] = 0.0
    return Wp

def err(Wp): return float(np.linalg.norm(X @ W.T - X @ Wp.T) / np.linalg.norm(X @ W.T))
print("magnitude only, 50% sparse, error:", round(err(prune(np.abs(W))), 3))
print("Wanda |W| x |X|, 50% sparse, error:", round(err(prune(np.abs(W) * act)), 3))
