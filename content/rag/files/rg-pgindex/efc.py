# 1.2 Building and running pgvector indexes
# Example "efc" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Build a one layer HNSW style graph with different ef_construction values and measure search recall
import numpy as np

rng = np.random.default_rng(1)
data = rng.normal(size=(500, 8)).astype(np.float32)
queries = data[rng.choice(500, 25, replace=False)] + rng.normal(scale=0.1, size=(25, 8))
dist = lambda a, B: ((B - a) ** 2).sum(-1)

def beam(nb, q, ef, n):
    seen, found, front, checks = {0}, [0], [0], 1
    while front:
        front.sort(key=lambda j: dist(q, data[j]))
        cur = front.pop(0)
        if len(found) >= ef and dist(q, data[cur]) > dist(q, data[found[-1]]):
            break
        for j in nb[cur]:
            if j in seen or j >= n:
                continue
            seen.add(j); checks += 1
            found.append(j); front.append(j)
            found.sort(key=lambda k: dist(q, data[k])); found = found[:ef]
    return found, checks

def build(M, efc):
    nb, total = [[] for _ in data], 0
    for i in range(1, len(data)):
        cand, c = beam(nb, data[i], efc, i)
        total += c
        for j in cand[:M]:
            nb[i].append(j); nb[j].append(i)
            if len(nb[j]) > 2 * M:
                nb[j] = sorted(nb[j], key=lambda k: dist(data[j], data[k]))[:2 * M]
    return nb, total

for efc in [2, 8, 32]:
    nb, cost = build(4, efc)
    rec = np.mean([len(set(beam(nb, q, 10, len(data))[0][:10]) & set(np.argsort(dist(q, data))[:10].tolist())) / 10 for q in queries])
    print(f"ef_construction {efc:3d}: build checks {cost:7d}, search recall@10 {rec:.3f}")
