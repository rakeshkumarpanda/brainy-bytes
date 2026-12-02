# 2.1 Better retrieval: BM25, hybrid search and reranking
# Example "mmr" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Maximal marginal relevance: pick results that are relevant AND not repeats of each other
relevance = {"A": 0.90, "B": 0.89, "C": 0.70, "D": 0.60}       # similarity to the query
same = {("A", "B"): 0.98, ("A", "C"): 0.20, ("A", "D"): 0.30,     # similarity between results
        ("B", "C"): 0.25, ("B", "D"): 0.30, ("C", "D"): 0.10}
sim = lambda x, y: same.get((x, y), same.get((y, x), 1.0))

def mmr(k, lam=0.5):
    chosen, left = [], sorted(relevance)
    while left and len(chosen) < k:
        best = max(left, key=lambda d: lam * relevance[d] - (1 - lam) * max([sim(d, c) for c in chosen] or [0]))
        chosen.append(best)
        left.remove(best)
    return chosen

print("plain top 3:", sorted(relevance, key=relevance.get, reverse=True)[:3])
print("MMR top 3  :", mmr(3))
