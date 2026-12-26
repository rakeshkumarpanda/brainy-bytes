# 6.8 Monolith to microservices and back
# Example "lockstep" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Who has to be released together? The history of releases knows it better than any drawing.
from itertools import combinations
from collections import Counter

RELEASES = [                             # the services that went out on the same day for the same wish
    {"orders", "customers", "mail"}, {"orders", "customers"}, {"catalogue"}, {"orders", "customers", "stock"},
    {"catalogue"}, {"stock"}, {"orders", "customers"}, {"catalogue"}, {"mail"}, {"orders", "customers"},
]
alone, times, pairs = Counter(), Counter(), Counter()
for release in RELEASES:
    for s in release:
        times[s] += 1
        alone[s] += len(release) == 1
    for a, b in combinations(sorted(release), 2):
        pairs[a, b] += 1

for s in sorted(times):
    print(f"{s:10s} released {times[s]} times, alone {alone[s]} times")
for (a, b), n in pairs.most_common(3):
    share = n / (times[a] + times[b] - n)
    print(f"{a} + {b}: together {n} times, {share:.0%} of all releases of either")
