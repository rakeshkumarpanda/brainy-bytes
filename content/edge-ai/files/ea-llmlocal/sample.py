# 1.2 Running language models locally: memory, speed and engines
# Example "sample" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# The decode loop picks one token at a time: temperature and top-p change how adventurous it is
import numpy as np

words = ["the", "cat", "sat", "on", "a", "mat", "rug", "sofa"]
logits = np.array([0.5, 2.0, 1.0, 0.2, 0.1, 3.0, 2.6, 1.2])

def probs(logits, temperature):
    z = logits / temperature
    e = np.exp(z - z.max())
    return e / e.sum()

def top_p(p, keep):
    order = np.argsort(-p)
    cum = np.cumsum(p[order])
    chosen = order[: np.searchsorted(cum, keep) + 1]
    q = np.zeros_like(p); q[chosen] = p[chosen]
    return q / q.sum()

for t in [0.5, 1.0, 1.5]:
    p = top_p(probs(logits, t), 0.9)
    top = np.argsort(-p)[:3]
    print(f"temperature {t}: " + ", ".join(f"{words[i]} {p[i]:.2f}" for i in top), f"({(p > 0).sum()} words left after top-p 0.9)")
