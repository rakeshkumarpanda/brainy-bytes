# 2.1 The transformer inside an LLM: attention, blocks and the KV cache
# Example "attention" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Scaled dot product attention with a causal mask, for 4 tokens and vectors of size 3
import numpy as np

np.random.seed(1)
X = np.random.randn(4, 3).round(2)            # 4 token vectors (after the embedding layer)
Wq, Wk, Wv = (np.random.randn(3, 3).round(2) for _ in range(3))
Q, K_, V = X @ Wq, X @ Wk, X @ Wv             # queries, keys, values

scores = Q @ K_.T / np.sqrt(3)                # how well each query matches each key
mask = np.triu(np.ones((4, 4)), k=1) == 1     # True above the diagonal: the future
scores[mask] = -np.inf                        # the future gets weight 0 after softmax
weights = np.exp(scores - scores.max(axis=1, keepdims=True))
weights = weights / weights.sum(axis=1, keepdims=True)
print("attention weights (each row sums to 1):\n", weights.round(2))
out = weights @ V                             # each token becomes a weighted mix of values
print("output shape:", out.shape)
