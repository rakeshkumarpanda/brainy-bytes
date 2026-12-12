# 1.2 Keyword search: inverted indexes, TF-IDF and BM25
# Example "bm25" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# BM25 from scratch, with the Lucene IDF formula
import math

pages = ["refund policy refund within 7 days of delivery",
         "shipping to every state takes 3 to 5 days",
         "return a damaged product and get a full refund",
         "gift cards cannot be refunded"]
docs = [p.split() for p in pages]
N = len(docs)
avgdl = sum(len(d) for d in docs) / N

def idf(word):
    n = sum(1 for d in docs if word in d)
    return math.log((N - n + 0.5) / (n + 0.5) + 1)

def bm25(query, doc, k1=1.2, b=0.75):
    score = 0.0
    for word in query.split():
        f = doc.count(word)
        score += idf(word) * f * (k1 + 1) / (f + k1 * (1 - b + b * len(doc) / avgdl))
    return score

query = "refund days"
for i, d in sorted(enumerate(docs), key=lambda x: -bm25(query, x[1])):
    print(f"page {i + 1}: {bm25(query, d):.3f}  {pages[i]}")
