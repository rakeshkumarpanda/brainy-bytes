# 2.6 Rate limiting and load shedding
# Example "gcra" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# GCRA: the same decisions as a token bucket, with one number instead of two.
import random

STEP, SIZE = 2000, 4                      # one request every 2,000 ms, and up to 4 at once

def bucket(now, s):
    tokens, last = s.get("b", (SIZE * STEP, 0))         # counted in ms, so that nothing is rounded
    tokens = min(SIZE * STEP, tokens + now - last)
    ok = tokens >= STEP
    s["b"] = (tokens - STEP if ok else tokens, now)
    return ok

def gcra(now, s):
    due = max(s.get("due", 0), now)                     # when the next request would come at an even pace
    ok = due - now <= (SIZE - 1) * STEP                 # how far ahead of the pace may somebody be
    if ok:
        s["due"] = due + STEP
    return ok

random.seed(8)
now, state, yes, same = 0, {}, 0, 0
for _ in range(100):
    now += random.randrange(2600)
    a, b = bucket(now, state), gcra(now, state)
    yes += a
    same += a == b
print("allowed", yes, "of 100, equal decisions:", same)
