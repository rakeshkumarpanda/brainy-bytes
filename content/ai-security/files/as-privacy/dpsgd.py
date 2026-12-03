# 1.3 Privacy attacks and differential privacy: models that forget the details
# Example "dpsgd" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The two steps that make DP-SGD private: clip each example's gradient, then add Gaussian noise to the sum
import numpy as np

rng = np.random.default_rng(0)
grads = np.array([[0.2, 0.1], [5.0, -4.0], [0.3, 0.2]])     # one example (a rare record) has a huge gradient
C, sigma = 1.0, 1.1                                        # clip norm and noise multiplier

norms = np.linalg.norm(grads, axis=1, keepdims=True)
clipped = grads * np.minimum(1, C / norms)                 # no single record can push more than C
noisy_sum = clipped.sum(axis=0) + rng.normal(0, sigma * C, size=2)
print("norms before clipping:", norms.ravel().round(2))
print("norms after clipping: ", np.linalg.norm(clipped, axis=1).round(2))
print("noisy average gradient:", (noisy_sum / len(grads)).round(3))
