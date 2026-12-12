# 5.4 Improving the question
# Example "multi" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Multi query retrieval: search several phrasings, fuse with reciprocal rank fusion
docs = {
    "d1": "refunds for the xj-4471 are paid within 7 days",
    "d2": "money goes back to the card you paid with",
    "d3": "returns need the original box",
    "d4": "delivery takes 2 to 5 days",
}
variants = ["xj-4471 refund time", "when do i get my money back", "how many days for a refund"]

def search(q):
    words = set(q.split())
    hits = [(len(words & set(t.split())), d) for d, t in docs.items()]
    return [d for s, d in sorted(hits, key=lambda h: (-h[0], h[1])) if s > 0]

fused = {}
for v in variants:
    ranked = search(v)
    print(f"{v!r:30} -> {ranked}")
    for r, d in enumerate(ranked, start=1):
        fused[d] = fused.get(d, 0) + 1 / (60 + r)
print("fused:", sorted(fused, key=fused.get, reverse=True))
