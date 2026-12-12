# 3.1 Set up your RAG lab: pgvector, a local embedding model and starter code
# Example "disk" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# How much disk will the lab need for 10,000 chunks of 768 numbers, with an HNSW index?
chunks, dims = 10_000, 768
vectors_mb = chunks * dims * 4 / 1e6            # float32
text_mb = chunks * 1_500 / 1e6                  # about 1,500 characters of text per chunk
index_mb = vectors_mb * 1.3                     # HNSW stores copies of the vectors plus graph links (rough rule)
print(f"vectors {vectors_mb:.1f} MB, text {text_mb:.1f} MB, HNSW index about {index_mb:.1f} MB")
print(f"total about {vectors_mb + text_mb + index_mb:.0f} MB, tiny for any laptop")
