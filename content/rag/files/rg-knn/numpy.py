# 1.1 Exact nearest neighbour search: the baseline every index is measured against
# Example "numpy" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The fast way to do exact search: one matrix product scores every vector at once
import numpy as np

rng = np.random.default_rng(0)
docs = rng.normal(size=(20_000, 384)).astype(np.float32)
docs /= np.linalg.norm(docs, axis=1, keepdims=True)          # unit vectors: dot product = cosine
q = docs[123] + 0.1 * rng.normal(size=384).astype(np.float32)
q /= np.linalg.norm(q)

scores = docs @ q                                             # 20,000 dot products in one call
top = np.argpartition(-scores, 5)[:5]                         # the best 5, in no particular order
top = top[np.argsort(-scores[top])]                           # sort just those 5
print("top 5 ids:", top.tolist())
print("multiply and add steps:", docs.shape[0] * docs.shape[1])
