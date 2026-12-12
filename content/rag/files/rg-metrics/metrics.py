# 2.3 Measuring retrieval quality
# Example "metrics" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Precision, recall, reciprocal rank and nDCG for one ranked list
import math

rels = [0, 2, 1, 0, 2]      # relevance of results 1..5 (0 no, 1 partly, 2 fully)
total_relevant = 3          # relevant pages that exist for this question
k = 5

top = rels[:k]
hits = sum(1 for r in top if r > 0)
precision = hits / k
recall = hits / total_relevant
first = next((i for i, r in enumerate(rels) if r > 0), None)
rr = 0 if first is None else 1 / (first + 1)

def dcg(values):
    return sum((2 ** r - 1) / math.log2(i + 2) for i, r in enumerate(values))

ndcg = dcg(top) / dcg(sorted(rels, reverse=True)[:k])
print(f"precision@{k} = {precision:.3f}")
print(f"recall@{k}    = {recall:.3f}")
print(f"RR           = {rr:.3f}")
print(f"nDCG@{k}      = {ndcg:.3f}")
