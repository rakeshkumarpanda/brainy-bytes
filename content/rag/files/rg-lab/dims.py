# 3.1 Set up your RAG lab: pgvector, a local embedding model and starter code
# Example "dims" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The most common first bug: the model's vector size does not match the column size
column_dims = 768                    # CREATE TABLE ... embedding vector(768)
models = {"embeddinggemma": 768, "all-MiniLM-L6-v2": 384, "text-embedding-3-small": 1536}

for name, dims in models.items():
    ok = dims == column_dims
    print(f"{name:24s} {dims:5d} dims -> {'fits' if ok else 'ERROR: expected 768 dimensions, not ' + str(dims)}")
