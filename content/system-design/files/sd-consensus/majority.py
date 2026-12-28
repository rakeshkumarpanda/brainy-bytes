# 4.4 Consensus, leases and coordination
# Example "majority" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Why a majority? Two groups of more than half always share a member.
from itertools import combinations
from math import comb

members = "ABCDE"
def always_meet(size):
    groups = list(combinations(members, size))
    return all(set(a) & set(b) for a in groups for b in groups)

for size in range(1, 6):
    print(f"groups of {size} out of 5: any two share a member:", always_meet(size))

print()
down = 0.01                                    # each machine is down 1 percent of the time
print("machines   majority   may fail   no majority available")
for n in (1, 2, 3, 4, 5, 7):
    need = n // 2 + 1
    bad = sum(comb(n, k) * down ** k * (1 - down) ** (n - k) for k in range(n - need + 1, n + 1))
    print(f"{n:8d} {need:10d} {n - need:10d}   {bad:10.6%}")
