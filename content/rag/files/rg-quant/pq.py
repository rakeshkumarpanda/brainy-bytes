# 2.1 Quantisation: smaller vectors, same answers
# Example "pq" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Product quantisation: split each vector into parts and store, for each part, the id of its nearest small centroid
import numpy as np

rng = np.random.default_rng(7)
d, m, ks = 16, 4, 16                    # 16 numbers, 4 parts of 4 numbers, 16 centroids per part
data = rng.normal(size=(3000, d)).astype(np.float32)
sub = d // m

books, codes = [], np.zeros((3000, m), dtype=np.uint8)
for j in range(m):
    part = data[:, j * sub:(j + 1) * sub]
    cen = part[rng.choice(3000, ks, replace=False)]
    for _ in range(8):                  # a few k-means rounds per part
        lab = np.argmin(((part[:, None] - cen[None]) ** 2).sum(-1), axis=1)
        cen = np.array([part[lab == c].mean(0) if (lab == c).any() else cen[c] for c in range(ks)])
    books.append(cen)
    codes[:, j] = lab

def pq_dist(q):
    tables = [((books[j] - q[j * sub:(j + 1) * sub]) ** 2).sum(1) for j in range(m)]  # m small lookup tables
    return sum(tables[j][codes[:, j]] for j in range(m))

q = rng.normal(size=d)
true10 = set(np.argsort(((data - q) ** 2).sum(1))[:10].tolist())
pq100 = np.argsort(pq_dist(q))[:100]
print("bytes per vector:", data[0].nbytes, "as float32,", m, "as PQ codes")
print("true top 10 inside the PQ top 100:", len(true10 & set(pq100.tolist())), "of 10")
