# 2.1 Quantisation: smaller vectors, same answers
# Example "binary" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Binary quantisation: keep only the sign, search with Hamming distance, then re-rank with the full vectors
import numpy as np

rng = np.random.default_rng(5)
centres = rng.normal(size=(50, 384))                   # real embeddings form topic groups, so do these
data = (centres[rng.integers(0, 50, 5000)] + rng.normal(scale=0.5, size=(5000, 384))).astype(np.float32)
data /= np.linalg.norm(data, axis=1, keepdims=True)
queries = data[rng.choice(5000, 30, replace=False)] + rng.normal(scale=0.02, size=(30, 384))

bits = data > 0                                        # 384 bits = 48 bytes instead of 1,536 bytes

def exact(q):
    return np.argsort(-(data @ q))[:10]

def binary_rerank(q, shortlist):
    ham = (bits != (q > 0)).sum(1)                     # Hamming distance: count differing bits
    cand = np.argsort(ham, kind="stable")[:shortlist]  # cheap first pass over bits
    return cand[np.argsort(-(data[cand] @ q))[:10]]    # exact scores for the shortlist only

for shortlist in [10, 40, 100]:
    r = np.mean([len(set(exact(q)) & set(binary_rerank(q, shortlist))) / 10 for q in queries])
    label = "binary only" if shortlist == 10 else f"binary + re-rank {shortlist}"
    print(f"{label:22s} recall@10 = {r:.3f}")
print("memory per vector:", data[0].nbytes, "bytes as float32,", 384 // 8, "bytes as bits")
