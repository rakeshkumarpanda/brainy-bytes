# 1.3 Latency numbers, percentiles and estimation
# Example "queueing" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Why servers slow down long before 100 percent busy. A simple queue (M/M/1):
# time in system W = service time / (1 - utilisation)
service_ms = 10
for busy in (0.10, 0.50, 0.70, 0.80, 0.90, 0.95, 0.99):
    w = service_ms / (1 - busy)
    print(f"{busy:4.0%} busy -> a request spends {w:6.0f} ms inside ({w / service_ms:4.0f} x the work)")
