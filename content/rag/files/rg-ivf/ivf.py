# 1.2 IVF: search only the nearest clusters
# Example "ivf" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A tiny IVF index: train centroids, file every vector under its nearest centroid, then probe a few lists
import numpy as np

rng = np.random.default_rng(0)
centres = rng.uniform(0, 10, size=(20, 8))
data = (centres[rng.integers(0, 20, 5000)] + rng.normal(scale=1.0, size=(5000, 8))).astype(np.float32)

# train: k-means with 20 lists (a few rounds are enough here)
cen = data[rng.choice(5000, 20, replace=False)]
for _ in range(10):
    lab = np.argmin(((data[:, None, :] - cen[None]) ** 2).sum(-1), axis=1)
    cen = np.array([data[lab == j].mean(0) if (lab == j).any() else cen[j] for j in range(20)])
lists = {j: np.where(lab == j)[0] for j in range(20)}

def search(q, k, nprobe):
    order = np.argsort(((cen - q) ** 2).sum(1))[:nprobe]
    ids = np.concatenate([lists[j] for j in order])
    d = ((data[ids] - q) ** 2).sum(1)
    return ids[np.argsort(d)[:k]], len(ids)

queries = data[rng.choice(5000, 50, replace=False)] + rng.normal(scale=0.3, size=(50, 8))
truth = [set(np.argsort(((data - q) ** 2).sum(1))[:10]) for q in queries]
for nprobe in [1, 2, 4, 8, 20]:
    rec, scanned = 0, 0
    for q, t in zip(queries, truth):
        got, n = search(q, 10, nprobe)
        rec += len(t & set(got.tolist())) / 10
        scanned += n
    print(f"nprobe {nprobe:2d}: recall@10 {rec / 50:.3f}, scanned {scanned / 50:6.0f} of 5000 vectors")
