# 2.7 Search and typeahead
# Example "quality" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Two versions of a search, one question, and pages that people have judged: 2 = just right, 1 = fine, 0 = wrong.
from math import log2

judged = {"A": 2, "B": 1, "C": 0, "D": 0, "E": 2, "F": 0}
old = ["C", "A", "D", "B", "F"]
new = ["A", "E", "C", "B", "D"]

def precision(hits, k):
    return sum(judged[p] > 0 for p in hits[:k]) / k

def recall(hits, k):
    return sum(judged[p] > 0 for p in hits[:k]) / sum(g > 0 for g in judged.values())

def dcg(grades):
    return sum(g / log2(place + 1) for place, g in enumerate(grades, start=1))     # lower places count less

def ndcg(hits, k):
    best = sorted(judged.values(), reverse=True)[:k]
    return dcg([judged[p] for p in hits[:k]]) / dcg(best)                          # 1 is a perfect order

for name, hits in (("old", old), ("new", new)):
    print(name, hits, f"precision {precision(hits, 5):.2f}  recall {recall(hits, 5):.2f}  nDCG {ndcg(hits, 5):.3f}")
