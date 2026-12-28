# 6.7 Resilience: when the neighbours are in trouble
# Example "jitter" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# 1,000 clients fail in the same moment. When do they come back? We count the arrivals in each 100 ms.
import random
random.seed(7)

def arrivals(pause):
    buckets = {}
    for _ in range(1000):
        t = 0
        for attempt in range(4):
            t += pause(attempt)
            buckets[int(t // 100)] = buckets.get(int(t // 100), 0) + 1
    return buckets

ways = {
    "always 1 second": lambda a: 1000,
    "1, 2, 4, 8 seconds": lambda a: 1000 * 2 ** a,
    "the same with chance": lambda a: random.uniform(0, 1000 * 2 ** a),
}
for name, pause in ways.items():
    b = arrivals(pause)
    print(f"{name:22s} largest crowd in 100 ms: {max(b.values()):5d}   last arrival after {max(b) / 10:.0f} s")
