# 1.1 Thread groups: shape the crowd of virtual users
# Example "starts" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Classic Thread Group: when does each thread start, and when does the test end?
threads, ramp, duration = 10, 100, 300
gap = ramp / threads
for i in [0, 1, 2, 9]:
    print(f"thread {i + 1:2d} starts at {i * gap:5.1f} s")
print("the 10th thread starts at", 9 * gap, "s, not", ramp, "s")
print("all threads stop at", duration, "s (loops set to infinite)")
