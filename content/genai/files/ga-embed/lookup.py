# 1.3 Embeddings: vectors that carry meaning
# Example "lookup" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# An embedding table is just a big matrix: one row of numbers per token id
import numpy as np

vocab = {"the": 0, "cat": 1, "dog": 2, "car": 3}
rng = np.random.default_rng(0)
E = rng.normal(size=(len(vocab), 4)).round(2)   # 4 tokens, 4 numbers each (real models: 100k tokens, 4096+ numbers)

ids = [vocab[w] for w in "the cat".split()]
print("token ids:", ids)
print("their vectors:\n", E[ids])                # looking up rows is all an embedding layer does
print("table shape:", E.shape, "->", E.size, "learned numbers")
