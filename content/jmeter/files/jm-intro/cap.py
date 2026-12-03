# 1.1 What performance testing is and why it matters
# Example "cap" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Capacity of a server: workers x (1000 / work time in ms) requests per second
def capacity(workers, work_ms):
    return workers * 1000 / work_ms

print("8 workers, 40 ms each :", capacity(8, 40), "requests per second")
print("16 workers, 40 ms each:", capacity(16, 40), "requests per second")
need = 300
print("Enough for 300 per second with 8 workers?", capacity(8, 40) >= need)
