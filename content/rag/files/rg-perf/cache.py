# 1.2 Speed and cost
# Example "cache" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An exact answer cache keyed by a normalised question, with a time limit on each entry
import time

cache, TTL = {}, 3600

def key(q):
    return " ".join(q.lower().replace("?", "").split())

def ask(q, now):
    k = key(q)
    hit = cache.get(k)
    if hit and now - hit[1] < TTL:
        return hit[0], "cache"
    answer = f"(model answer for: {k})"     # the slow, paid path
    cache[k] = (answer, now)
    return answer, "model"

t0 = 1_000_000
for q, t in [("How long do refunds take?", t0), ("how long do  refunds take", t0 + 60),
             ("How long do refunds take?", t0 + 4000), ("Battery life?", t0 + 4001)]:
    print(f"{q!r:30} -> {ask(q, t)[1]}")
