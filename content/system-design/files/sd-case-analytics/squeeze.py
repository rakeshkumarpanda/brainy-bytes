# 8.10 Design ad click counting, top lists, metrics and leaderboards
# Example "squeeze" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Sixty measurements of one server, one for each second. We keep one line for the minute. What survives?
import math
from bisect import bisect_right

times = [20] * 57 + [900, 950, 980]              # milliseconds: three seconds of this minute were terrible
print("average:", round(sum(times) / 60, 1), " largest:", max(times))

# Two servers with different load. The average of the averages is wrong, and so is the average of percentiles.
busy, quiet = [100] * 900 + [300] * 100, [10] * 9 + [2000]
avg = lambda v: sum(v) / len(v)
p99 = lambda v: sorted(v)[math.ceil(len(v) * 0.99) - 1]
print("average of two averages:", (avg(busy) + avg(quiet)) / 2, "  true average:", round(avg(busy + quiet), 1))
print("average of two p99:     ", (p99(busy) + p99(quiet)) / 2, "  true p99:", p99(busy + quiet))

# Counts in fixed boxes can be added, for any number of servers and minutes.
edges = [10, 25, 50, 100, 250, 500, 1000, 2500]
boxes = lambda v: [bisect_right(sorted(v), e) for e in edges]           # how many are at most 10, at most 25, ...
both = [a + b for a, b in zip(boxes(busy), boxes(quiet))]
need = math.ceil(both[-1] * 0.99)
print("p99 from added boxes: at most", next(e for e, n in zip(edges, both) if n >= need), "ms")
