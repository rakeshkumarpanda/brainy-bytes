# 6.7 Resilience: when the neighbours are in trouble
# Example "shuffle" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Shuffle sharding: how many hands are there, and how much do two hands share?
from math import comb

def overlap(servers, hand):
    """Chance that another random hand shares exactly k servers with mine."""
    return [comb(hand, k) * comb(servers - hand, hand - k) / comb(servers, hand) for k in range(hand + 1)]

for servers, hand in ((8, 2), (20, 4), (100, 5), (2048, 4)):
    p = overlap(servers, hand)
    print(f"{servers} servers, {hand} for each customer: {comb(servers, hand):,} hands")
    print("   shares 0, 1, 2 ... with me:", "  ".join(f"{x:.2%}" for x in p[:3]), " all:", f"1 in {comb(servers, hand):,}")
customers = 1000
print("one bad customer among", customers, "on 8 servers takes down with him")
print("   everybody on all servers:", customers - 1)
print("   four fixed pairs        :", round((customers - 1) / 4))
print("   hands of two            : about", round((customers - 1) / comb(8, 2)))
