# 2.1 The numbers that matter: response time, percentiles, throughput and Little's law
# Example "apdex" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Apdex with JMeter's default thresholds: satisfied <= 500 ms, tolerating <= 1500 ms, the rest frustrated
times = [120, 300, 450, 700, 900, 1200, 1600, 2500, 400, 350]
T, F = 500, 1500
sat = sum(t <= T for t in times)
tol = sum(T < t <= F for t in times)
fru = len(times) - sat - tol
apdex = (sat + tol / 2) / len(times)
print("satisfied", sat, "tolerating", tol, "frustrated", fru)
print("Apdex =", apdex)
