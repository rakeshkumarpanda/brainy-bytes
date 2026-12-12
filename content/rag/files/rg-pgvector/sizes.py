# 1.1 pgvector: vectors inside PostgreSQL
# Example "sizes" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Bytes per value for each pgvector type, using the formulas from the pgvector reference
def size(kind, dims, nonzero=0):
    return {"vector": 4 * dims + 8, "halfvec": 2 * dims + 8, "bit": dims // 8 + 8, "sparsevec": 8 * nonzero + 16}[kind]

for dims in [384, 768, 1536, 3072]:
    v, h, b = size("vector", dims), size("halfvec", dims), size("bit", dims)
    over = "over 2 kB, TOASTed" if v > 2032 else "fits in the row"
    print(f"{dims:5d} dims: vector {v:6d} B ({over}), halfvec {h:5d} B, bit {b:4d} B")
print("sparsevec with 120 non zero values:", size("sparsevec", 30000, 120), "B")
