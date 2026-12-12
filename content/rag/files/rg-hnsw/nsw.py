# 1.3 HNSW: graph search with motorways and side streets
# Example "nsw" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A one layer navigable graph with beam search (the bottom layer of HNSW), and recall as ef grows
import numpy as np

rng = np.random.default_rng(2)
X = rng.normal(size=(2000, 8)).astype(np.float32)
M = 8
# link each point to its M nearest neighbours (built exactly here, HNSW builds it greedily)
d2 = ((X[:, None, :] - X[None, :, :]) ** 2).sum(-1)
nbrs = np.argsort(d2, axis=1)[:, 1:M + 1]

def search(q, ef, start=0):
    dist = lambda i: float(((X[i] - q) ** 2).sum())
    seen, cand, best = {start}, [(dist(start), start)], [(dist(start), start)]
    checks = 1
    while cand:
        cand.sort(); d, c = cand.pop(0)
        if d > best[-1][0] and len(best) >= ef:
            break
        for n in nbrs[c]:
            if n in seen:
                continue
            seen.add(n); checks += 1
            dn = dist(n)
            if len(best) < ef or dn < best[-1][0]:
                cand.append((dn, n)); best.append((dn, n)); best.sort(); best = best[:ef]
    return [i for _, i in best], checks

Q = rng.normal(size=(30, 8)).astype(np.float32)
truth = [set(np.argsort(((X - q) ** 2).sum(1))[:10]) for q in Q]
for ef in [10, 20, 40, 80]:
    rec, work = 0, 0
    for q, t in zip(Q, truth):
        got, c = search(q, ef)
        rec += len(t & set(got[:10])) / 10
        work += c
    print(f"ef {ef:3d}: recall@10 {rec / 30:.3f}, distance checks {work / 30:6.0f} of 2000")
