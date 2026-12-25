# 4.4 Consensus, leases and coordination
# Example "election" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Five servers, no leader. How often does the first try elect one, and how long is the gap?
import random

def first_try(low, high, travel, rnd):
    """Timers run out at random moments. Whoever is first asks for votes. Returns (elected, time)."""
    timers = sorted(rnd.uniform(low, high) for _ in range(5))
    first = timers[0]
    candidates = [t for t in timers if t <= first + travel]     # they had not heard of the first one yet
    votes = {t: 1 for t in candidates}                          # each candidate votes for itself
    for _ in range(5 - len(candidates)):
        votes[min(candidates, key=lambda t: t + rnd.uniform(0.5, 1.5) * travel)] += 1
    return max(votes.values()) >= 3, first + 2 * travel

print("timer range     elected at the first try   average time")
for low, high in ((150, 150), (150, 155), (150, 175), (150, 200), (150, 300)):
    rnd = random.Random(7)
    runs = [first_try(low, high, 10, rnd) for _ in range(10_000)]
    good = sum(ok for ok, _ in runs)
    time = sum(t for _, t in runs) / len(runs)
    print(f"{low} to {high} ms   {good / len(runs):22.1%}   {time:9.0f} ms")
