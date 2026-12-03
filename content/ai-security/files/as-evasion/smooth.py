# 1.1 Adversarial examples and robustness: measuring and hardening models
# Example "smooth" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Randomized smoothing (the idea behind certified robustness): predict by majority vote over noisy copies
import numpy as np

rng = np.random.default_rng(1)
w, b = np.array([2.0, -1.0]), -1.0
base = lambda X: (X @ w + b > 0).astype(int)

def smoothed(x, sigma=0.3, n=2000):
    votes = base(x + rng.normal(0, sigma, size=(n, 2)))
    p = votes.mean()
    return int(p > 0.5), max(p, 1 - p)

for x in [np.array([2.0, 0.5]), np.array([0.9, 0.7])]:
    label, conf = smoothed(x)
    print(f"x={x}  smoothed label={label}  vote share={conf:.2f}  (higher share means a larger certified radius)")
