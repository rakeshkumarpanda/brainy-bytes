# 2.1 Quantisation: smaller vectors, same answers
# Example "memory" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Memory for 10 million vectors of 1,024 numbers in each format (pgvector adds 8 bytes per value)
n, d = 10_000_000, 1024
formats = [("vector (float32)", 4 * d + 8), ("halfvec (float16)", 2 * d + 8),
           ("int8 scalar", d + 8), ("bit (binary)", d // 8 + 8), ("vector, 256 dims (Matryoshka)", 4 * 256 + 8)]
for name, per in formats:
    print(f"{name:30s} {per:5d} bytes each, {n * per / 2**30:6.1f} GiB in all")
