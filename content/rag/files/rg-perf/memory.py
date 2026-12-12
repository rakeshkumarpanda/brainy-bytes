# 1.2 Speed and cost
# Example "memory" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How much memory do the vectors need? pgvector: 4 bytes per dimension plus 8 per vector
def size_gb(rows, dims, kind="vector"):
    per = {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8}[kind]
    return rows * per / 1e9

for rows in [100_000, 1_000_000, 10_000_000]:
    line = ", ".join(f"{k} {size_gb(rows, 768, k):6.2f} GB" for k in ["vector", "halfvec", "bit"])
    print(f"{rows:>10,} chunks x 768 dims: {line}")
