# 1.1 Adversarial examples and robustness: measuring and hardening models
# Example "noise" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Robustness test: does the prediction stay the same under small random changes? (a cheap first check)
import numpy as np

rng = np.random.default_rng(0)
w, b = np.array([2.0, -1.0]), -1.0
predict = lambda X: (X @ w + b > 0).astype(int)

x = np.array([0.9, 0.7])
for eps in [0.05, 0.1, 0.2, 0.4]:
    trials = x + rng.uniform(-eps, eps, size=(1000, 2))
    same = (predict(trials) == predict(x[None])[0]).mean()
    print(f"noise up to {eps:.2f}: prediction unchanged in {same:.1%} of 1000 tries")
