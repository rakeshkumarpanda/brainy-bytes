# 2.4 Listeners: read results and save them the right way
# Example "agg" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Build an Aggregate Report row from raw samples, the way JMeter does
samples = [120, 95, 140, 110, 900, 130, 105, 160, 98, 115]   # ms
failed = 1
seconds = 5.0                     # first start to last end
s = sorted(samples)
n = len(s)
def line(p):                      # JMeter rank: round(p x n), at least 1
    return s[max(1, round(p / 100 * n)) - 1]
print("samples :", n)
print("average :", sum(s) / n)
print("median  :", line(50))
print("90% line:", line(90))
print("min, max:", s[0], s[-1])
print("error % :", 100 * failed / n)
print("throughput per second:", n / seconds)
