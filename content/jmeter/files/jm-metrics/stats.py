# 2.1 The numbers that matter: response time, percentiles, throughput and Little's law
# Example "stats" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Response times in ms from one HTTP request in a test
times = [120, 95, 110, 130, 105, 3000, 115, 100, 125, 98]
n = len(times)
s = sorted(times)
avg = sum(times) / n

def pct(sorted_list, p):
    # JMeter's Aggregate Report: the value at rank round(p x n), at least rank 1
    k = int(p / 100 * len(sorted_list) + 0.5)
    k = max(1, min(len(sorted_list), k))
    return sorted_list[k - 1]

var = sum((t - avg) ** 2 for t in times) / n        # population variance, like JMeter
print("average:", avg)
print("median :", pct(s, 50), " p90:", pct(s, 90), " p95:", pct(s, 95), " p99:", pct(s, 99))
print("min, max:", s[0], s[-1])
print("std dev:", round(var ** 0.5, 1))
