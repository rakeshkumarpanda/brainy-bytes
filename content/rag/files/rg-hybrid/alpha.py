# 5.2 Hybrid search: keywords and meaning together
# Example "alpha" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Tune alpha on labelled questions: pick the value with the best average reciprocal rank of the right page
labelled = [  # (keyword scores, meaning scores, the right page)
    ({"a": 9.0, "b": 1.0}, {"b": 0.9, "a": 0.5, "c": 0.4}, "a"),
    ({}, {"c": 0.95, "a": 0.6, "b": 0.2}, "c"),
    ({"b": 4.0, "c": 3.5}, {"c": 0.8, "b": 0.7, "a": 0.1}, "c"),
]

def norm(s):
    if not s:
        return {}
    lo, hi = min(s.values()), max(s.values())
    return {d: (v - lo) / (hi - lo or 1) for d, v in s.items()}

def mrr(alpha):
    total = 0
    for kw, me, right in labelled:
        kn, mn = norm(kw), norm(me)
        score = {d: alpha * mn.get(d, 0) + (1 - alpha) * kn.get(d, 0) for d in set(kn) | set(mn)}
        order = sorted(score, key=lambda d: (-score[d], d))
        total += 1 / (order.index(right) + 1)
    return total / len(labelled)

for a in [0.0, 0.25, 0.5, 0.75, 1.0]:
    print(f"alpha {a:4.2f}: MRR {mrr(a):.3f}")
