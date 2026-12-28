# 4.4 Consensus, leases and coordination
# Example "gossip" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A piece of news spreads by gossip: each round, everybody who knows it tells a few others at random.
import random

def rounds(n, fanout, lost, rnd):
    knows, count = {0}, 0
    while len(knows) < n:
        told = set()
        for _ in knows:
            for other in rnd.sample(range(n), fanout):
                if rnd.random() >= lost:
                    told.add(other)
        knows |= told
        count += 1
    return count

print("machines   rounds, 3 each   rounds, half of all messages lost   messages for one machine per round")
for n in (10, 100, 1000, 10_000):
    rnd = random.Random(3)
    clean = sum(rounds(n, 3, 0.0, rnd) for _ in range(20)) / 20
    noisy = sum(rounds(n, 3, 0.5, rnd) for _ in range(20)) / 20
    print(f"{n:8d} {clean:14.1f} {noisy:22.1f} {3:30d}")

print("everybody asks everybody, 1000 machines:", 1000 * 999, "messages per round")
