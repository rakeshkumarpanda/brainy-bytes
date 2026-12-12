# 2.1 Monitoring a live system
# Example "drift" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Topic drift: which words are suddenly common in questions that got no answer?
from collections import Counter

last_week = ["refund time", "battery life", "refund card", "delivery days", "battery charging"]
this_week = ["xj-5000 battery", "xj-5000 price", "refund time", "xj-5000 release", "xj-5000 screen"]

before = Counter(w for q in last_week for w in q.split())
after = Counter(w for q in this_week for w in q.split())
new = {w: n for w, n in after.items() if n >= 2 and before[w] == 0}
print("new frequent words in unanswered questions:", new)
print("likely cause: a new product with no help pages in the index yet")
