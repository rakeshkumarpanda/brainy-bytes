# 7.1 Observability: seeing inside a running system
# Example "hist" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Three servers report how long their requests took. What is the p99 of all of them together?
import math
from bisect import bisect_right

def p(values, q):                                  # the value that q percent of the requests do not exceed
    return sorted(values)[math.ceil(q / 100 * len(values)) - 1]

busy = [20] * 980 + [900] * 20                     # 1,000 requests, 2 percent are very slow
calm = [15] * 99 + [40]                            # 100 requests
idle = [15] * 99 + [30]                            # 100 requests
servers = [busy, calm, idle]

each = [p(s, 99) for s in servers]
print("p99 of each server :", each)
print("average of the p99s:", round(sum(each) / 3))
print("p99 of all requests:", p(busy + calm + idle, 99))

bounds = [25, 50, 100, 500, 1000]                  # each server only counts how many requests were at most this slow
def count(values):
    return [bisect_right(sorted(values), b) for b in bounds]

total = [sum(col) for col in zip(*map(count, servers))]
print("buckets added up   :", dict(zip(bounds, total)))
rank = 0.99 * total[-1]
i = next(k for k, n in enumerate(total) if n >= rank)
below, low = total[i - 1], bounds[i - 1]
guess = low + (bounds[i] - low) * (rank - below) / (total[i] - below)
print(f"p99 from buckets   : between {low} and {bounds[i]} ms, estimated {guess:.0f}")
