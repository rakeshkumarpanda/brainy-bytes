# 1.2 The HTML dashboard report
# Example "pct" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Why the 90th percentile tells more than the average: numbers from the real Slow report row
import random
random.seed(7)
times = sorted(random.randint(100, 900) + 21 for _ in range(136))   # the plan asked for 100 to 900 ms, plus about 21 ms work
avg = sum(times) / len(times)
p90 = times[int(0.9 * len(times)) - 1]
print(f"average {avg:.0f} ms, 90th percentile {p90} ms, max {times[-1]} ms")
print("1 in 10 users waited at least", p90, "ms, which the average hides")
