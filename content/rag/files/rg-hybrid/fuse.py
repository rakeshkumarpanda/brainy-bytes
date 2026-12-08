# 5.2 Hybrid search: keywords and meaning together
# Example "fuse" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Two ways to fuse: reciprocal rank fusion, and a weighted sum of min max normalised scores
keyword = {"doc5": 7.1, "doc1": 3.2}                                  # BM25 scores, unbounded
meaning = {"doc2": 0.93, "doc3": 0.91, "doc5": 0.84, "doc4": 0.41, "doc1": 0.30}   # cosine similarity

def ranks(scores):
    return {d: r for r, d in enumerate(sorted(scores, key=scores.get, reverse=True), start=1)}

def rrf(*lists, k=60):
    out = {}
    for scores in lists:
        for d, r in ranks(scores).items():
            out[d] = out.get(d, 0) + 1 / (k + r)
    return sorted(out, key=out.get, reverse=True)

def minmax(scores):
    lo, hi = min(scores.values()), max(scores.values())
    return {d: (s - lo) / (hi - lo or 1) for d, s in scores.items()}

def weighted(alpha):
    kn, mn = minmax(keyword), minmax(meaning)
    docs = set(kn) | set(mn)
    out = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in docs}
    return sorted(out, key=lambda d: (-out[d], d))

print("RRF:          ", rrf(keyword, meaning))
for a in [0.2, 0.5, 0.8]:
    print(f"weighted a={a}:", weighted(a))
