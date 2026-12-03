# 1.1 Vector databases: search by meaning at scale
# Example "memory" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# How much memory does a vector index need? float32 = 4 bytes per number
def gb(n_vectors, dims, bytes_per_number=4):
    return n_vectors * dims * bytes_per_number / 1e9

for n, d in [(100_000, 384), (1_000_000, 768), (10_000_000, 1536)]:
    print(f"{n:>10,} vectors x {d:4d} dims = {gb(n, d):7.2f} GB as float32,"
          f" {gb(n, d, 1):6.2f} GB as int8")
print("Product quantization can store a 768 number vector in about 96 bytes (32 times smaller).")
