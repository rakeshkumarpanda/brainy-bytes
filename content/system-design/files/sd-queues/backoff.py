# 2.5 Queues and async work
# Example "backoff" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How long to wait before the next try: fixed, doubled, and doubled with full jitter.
import random

random.seed(3)
base, cap = 2, 60                                  # seconds

def doubled(attempt):
    return min(cap, base * 2 ** attempt)

print("try   doubled wait   three messages with full jitter")
for attempt in range(7):
    waits = [round(random.uniform(0, doubled(attempt)), 1) for _ in range(3)]
    print(f"{attempt + 1:3d}   {doubled(attempt):6d} s       ", waits)
