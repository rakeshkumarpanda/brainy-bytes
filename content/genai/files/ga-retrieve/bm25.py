# 2.1 Better retrieval: BM25, hybrid search and reranking
# Example "bm25" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# BM25 keyword scoring on a tiny corpus (k1 = 1.5, b = 0.75)
import math
docs = ["error code E42 on the printer", "the printer is out of paper",
        "reset your password from settings", "E42 means the paper tray is open"]
toks = [d.lower().split() for d in docs]
N, avgdl = len(toks), sum(len(t) for t in toks) / len(toks)
k1, b = 1.5, 0.75

def idf(term):
    n = sum(1 for t in toks if term in t)
    return math.log(1 + (N - n + 0.5) / (n + 0.5))

def bm25(query, t):
    s = 0.0
    for q in query.lower().split():
        f = t.count(q)
        s += idf(q) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(t) / avgdl))
    return s

query = "E42 printer"
for d, t in sorted(zip(docs, toks), key=lambda p: -bm25(query, p[1])):
    print(f"{bm25(query, t):.3f}  {d}")
