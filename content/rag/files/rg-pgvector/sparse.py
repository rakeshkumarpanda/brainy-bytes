# 3.1 pgvector: vectors inside PostgreSQL
# Example "sparse" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Read and write the sparsevec text format: {index:value,...}/dims, indexes start at 1
def to_sparse_text(values):
    parts = [f"{i}:{v:g}" for i, v in enumerate(values, start=1) if v != 0]
    return "{" + ",".join(parts) + "}/" + str(len(values))

def from_sparse_text(text):
    body, dims = text.split("/")
    out = [0.0] * int(dims)
    for pair in body.strip("{}").split(","):
        if pair:
            i, v = pair.split(":")
            out[int(i) - 1] = float(v)
    return out

dense = [1, 0, 2, 0, 3]
text = to_sparse_text(dense)
print(text)
print(from_sparse_text(text))
print(from_sparse_text("{2:0.5,9:1.25}/10"))
