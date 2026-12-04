# 2.1 The numbers that matter: response time, percentiles, throughput and Little's law
# Example "tput" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Throughput the JMeter way: requests divided by the time from the first start to the last end
samples = [  # (start time in ms, elapsed ms)
    (0, 200), (100, 250), (400, 180), (900, 300), (1500, 220), (2100, 260),
]
first_start = min(s for s, e in samples)
last_end = max(s + e for s, e in samples)
seconds = (last_end - first_start) / 1000
print("requests:", len(samples))
print("window  :", seconds, "s")
print("throughput:", round(len(samples) / seconds, 2), "per second")
