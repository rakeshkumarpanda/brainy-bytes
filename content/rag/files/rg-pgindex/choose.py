# 1.2 Building and running pgvector indexes
# Example "choose" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Pick the operator class from the distance your embedding model expects
OPS = {("vector", "cosine"): "vector_cosine_ops", ("vector", "l2"): "vector_l2_ops", ("vector", "inner"): "vector_ip_ops",
       ("halfvec", "cosine"): "halfvec_cosine_ops", ("bit", "hamming"): "bit_hamming_ops", ("sparsevec", "inner"): "sparsevec_ip_ops"}
OPERATOR = {"cosine": "<=>", "l2": "<->", "inner": "<#>", "hamming": "<~>"}

for col_type, metric in [("vector", "cosine"), ("halfvec", "cosine"), ("vector", "inner"), ("bit", "hamming")]:
    print(f"{col_type:8s} {metric:7s} -> CREATE INDEX ... USING hnsw (embedding {OPS[(col_type, metric)]}), "
          f"query with ORDER BY embedding {OPERATOR[metric]} :q LIMIT k")
