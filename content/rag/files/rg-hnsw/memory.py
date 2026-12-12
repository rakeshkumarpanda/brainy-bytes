# 1.3 HNSW: graph search with motorways and side streets
# Example "memory" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Rough HNSW memory: the vectors plus about 2 * M links of 4 bytes each on layer 0
def hnsw_mb(n, dims, M=16, bytes_per_num=4):
    vectors = n * dims * bytes_per_num
    links = n * 2 * M * 4 * 1.07            # layer 0 has up to 2M links, upper layers add a few percent
    return vectors / 1e6, links / 1e6

for n, d in [(100_000, 384), (1_000_000, 768), (10_000_000, 1536)]:
    v, l = hnsw_mb(n, d)
    print(f"{n:>11,} x {d:4d}: vectors {v:9.0f} MB + links {l:7.0f} MB = {v + l:9.0f} MB")
