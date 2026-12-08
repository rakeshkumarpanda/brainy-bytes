# 4.1 Pinecone: a managed vector database
# Example "cost" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Estimate monthly storage for a serverless index: records x (vector bytes + metadata bytes)
def gib(records, dims, metadata_bytes):
    return records * (4 * dims + metadata_bytes) / 2**30

for records in [100_000, 1_000_000, 10_000_000]:
    print(f"{records:>10,} records of 1,024 dims + 500 B metadata: {gib(records, 1024, 500):6.2f} GiB")
