# 1.2 HTTP requests and the managers that make JMeter act like a browser
# Example "parallel" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Embedded resources: one after another, or with a pool of parallel connections (default 6)
files_ms = [40, 35, 60, 25, 50, 45, 30, 55]
pool = 6
serial = sum(files_ms)
lanes = [0] * pool
for ms in sorted(files_ms, reverse=True):
    lanes[lanes.index(min(lanes))] += ms
print("one by one :", serial, "ms")
print("pool of", pool, ":", max(lanes), "ms")
