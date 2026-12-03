# 1.2 Data poisoning and backdoors: guarding what models learn from
# Example "knn" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Sanitise labels with nearest neighbours: drop points whose label disagrees with most of their neighbours
import numpy as np

rng = np.random.default_rng(3)
A = rng.normal([0, 0], 0.6, size=(20, 2))
B = rng.normal([3, 3], 0.6, size=(20, 2))
X = np.vstack([A, B])
y = np.array([0] * 20 + [1] * 20)
y_poisoned = y.copy()
y_poisoned[[2, 5, 9, 24, 31]] = 1 - y_poisoned[[2, 5, 9, 24, 31]]     # 5 labels flipped by a bad source

keep = []
for i in range(len(X)):
    d = np.linalg.norm(X - X[i], axis=1)
    nn = np.argsort(d)[1:6]                     # 5 nearest neighbours, not counting itself
    if (y_poisoned[nn] == y_poisoned[i]).sum() >= 3:
        keep.append(i)
removed = sorted(set(range(len(X))) - set(keep))
print("removed points:", removed)
print("flipped points:", [2, 5, 9, 24, 31])
