# 2.1 Quantisation: smaller vectors, same answers
# Example "scalar" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Scalar quantisation to int8: four times smaller, and the ranking barely changes
import numpy as np

rng = np.random.default_rng(3)
data = rng.normal(size=(4000, 128)).astype(np.float32)
queries = rng.normal(size=(30, 128)).astype(np.float32)

lo, hi = data.min(axis=0), data.max(axis=0)          # one range per dimension, learned from the data
scale = (hi - lo) / 255
codes = np.round((data - lo) / scale).astype(np.uint8)  # 1 byte per number
rebuilt = codes * scale + lo

def top10(base, q):
    return set(np.argsort(((base - q) ** 2).sum(1))[:10].tolist())

recall = np.mean([len(top10(data, q) & top10(rebuilt, q)) / 10 for q in queries])
print("float32 size:", data.nbytes // 1024, "KiB")
print("int8 size:   ", codes.nbytes // 1024, "KiB")
print("largest change in any number:", round(float(np.abs(rebuilt - data).max()), 4))
print("recall@10 of int8 search against float32 search:", round(float(recall), 3))
