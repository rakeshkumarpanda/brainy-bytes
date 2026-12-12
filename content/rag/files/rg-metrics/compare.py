# 5.5 Measuring retrieval quality
# Example "compare" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Compare two retrievers on a small golden set with hit rate@3 and MRR
golden = {                      # question -> the page that answers it
    "refund time xj-4471": "p1",
    "money back card": "p2",
    "battery life": "p3",
    "return without box": "p4",
}
keyword_only = {
    "refund time xj-4471": ["p1", "p5", "p2"],
    "money back card": ["p6", "p5", "p7"],
    "battery life": ["p3", "p1", "p6"],
    "return without box": ["p5", "p4", "p1"],
}
hybrid = {
    "refund time xj-4471": ["p1", "p2", "p5"],
    "money back card": ["p2", "p1", "p6"],
    "battery life": ["p3", "p6", "p1"],
    "return without box": ["p4", "p5", "p1"],
}

def evaluate(results):
    hit, rr = 0, 0.0
    for q, answer in golden.items():
        ranked = results[q][:3]
        if answer in ranked:
            hit += 1
            rr += 1 / (ranked.index(answer) + 1)
    n = len(golden)
    return hit / n, rr / n

for name, res in [("keyword only", keyword_only), ("hybrid", hybrid)]:
    h, m = evaluate(res)
    print(f"{name:13} hit@3 = {h:.2f}   MRR = {m:.3f}")
