# 5.2 Idempotency, the outbox, CDC and exactly once
# Example "threeways" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

import random


def run(way, events=1000, crash=0.05, seed=4):
    """Each event is worth 10 rupees. The worker may crash between its two steps."""
    rng = random.Random(seed)
    total, seen, deliveries = 0, set(), 0
    for event in range(events):
        while True:                                  # until the place behind this event is saved
            deliveries += 1
            crashed = rng.random() < crash
            if way == "save the place first":
                if not crashed:
                    total += 10
                break                                # the place is saved, whatever happened to the work
            if way == "work first" or event not in seen:
                total += 10
                seen.add(event)                      # in one transaction with the work
            if not crashed:
                break
    return deliveries, total


for way in ("save the place first", "work first", "work first, remember ids"):
    deliveries, total = run(way)
    print(f"{way:25s} {deliveries} deliveries  {total:6d} rupees  off by {total - 10000:+d}")
