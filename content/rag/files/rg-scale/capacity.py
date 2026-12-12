# 2.3 Scaling vector search
# Example "capacity" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Capacity plan: memory for vectors plus HNSW links, for different formats and sizes
def plan(n, dims, bytes_per_num, m=16):
    vectors = n * dims * bytes_per_num
    links = n * 2 * m * 8                      # rough: 2m neighbours on the bottom layer, 8 bytes each
    return (vectors + links) / 2**30

for n in [1_000_000, 10_000_000, 100_000_000]:
    f32, f16 = plan(n, 1024, 4), plan(n, 1024, 2)
    print(f"{n:>11,} vectors x 1,024 dims: float32 {f32:7.1f} GiB, halfvec {f16:7.1f} GiB")
