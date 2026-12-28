# 1.3 Latency numbers, percentiles and estimation
# Example "pct" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Twenty response times in ms from one minute of a service. Compare the mean with the percentiles.
times = [12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950]

def percentile(values, p):
    # nearest rank: the smallest value that at least p percent of the values are at or below
    ordered = sorted(values)
    rank = max(1, -(-p * len(ordered) // 100))     # ceiling of p * n / 100
    return ordered[int(rank) - 1]

mean = sum(times) / len(times)
print(f"mean {mean:.1f} ms")
for p in (50, 90, 95, 99):
    print(f"p{p:<3d} {percentile(times, p)} ms")
print("2 of 20 requests were slow, and the mean hides them: it is neither typical nor worst")
