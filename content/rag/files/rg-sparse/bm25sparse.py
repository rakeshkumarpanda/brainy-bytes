# 5.1 Sparse vectors and learned keywords
# Example "bm25sparse" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# BM25 written as sparse vectors: document weights x query ones = the BM25 score
import math

docs = ["refund policy for gift cards", "delivery time for orders", "refund time is seven days"]
toks = [d.split() for d in docs]
N, avgdl, k1, b = len(docs), sum(map(len, toks)) / len(docs), 1.2, 0.75
vocab = sorted({w for t in toks for w in t})
df = {w: sum(w in t for t in toks) for w in vocab}

def doc_vector(t):                       # one BM25 weight per distinct word, everything else is zero
    out = {}
    for w in set(t):
        tf = t.count(w)
        idf = math.log(1 + (N - df[w] + 0.5) / (df[w] + 0.5))
        out[vocab.index(w) + 1] = round(idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(t) / avgdl)), 4)
    return out

def query_vector(q):
    return {vocab.index(w) + 1: 1.0 for w in q.split() if w in vocab}

D = [doc_vector(t) for t in toks]
q = query_vector("refund time")
for d, vec in zip(docs, D):
    score = sum(vec.get(i, 0) * x for i, x in q.items())   # sparse inner product
    print(f"{score:.4f}  {d}")
print("sparse text of doc 3:", "{" + ",".join(f"{i}:{v}" for i, v in sorted(D[2].items())) + f"}}/{len(vocab)}")
