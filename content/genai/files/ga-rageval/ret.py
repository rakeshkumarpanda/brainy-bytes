# 2.2 Evaluating RAG: retrieval and answer quality
# Example "ret" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Retrieval metrics over a small test set: precision@k, recall@k, hit rate and MRR
tests = [   # (retrieved ids best first, truly relevant ids)
    (["c7", "c2", "c9"], {"c2", "c4"}),
    (["c1", "c5", "c3"], {"c1"}),
    (["c8", "c6", "c0"], {"c4"}),
]
k = 3
P, R, H, RR = [], [], [], []
for got, rel in tests:
    top = got[:k]
    hits = [d for d in top if d in rel]
    P.append(len(hits) / k)
    R.append(len(hits) / len(rel))
    H.append(1 if hits else 0)
    first = next((i for i, d in enumerate(top, 1) if d in rel), None)
    RR.append(1 / first if first else 0)
avg = lambda xs: round(sum(xs) / len(xs), 3)
print("precision@3", avg(P), " recall@3", avg(R), " hit rate", avg(H), " MRR", avg(RR))
