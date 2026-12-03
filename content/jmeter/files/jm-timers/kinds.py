# 2.2 Timers: think time, pacing and target rates
# Example "kinds" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# What the random timers give, 50 draws each (offset 1000 ms)
import random, statistics as st
random.seed(1)
uniform = [1000 + random.random() * 1000 for _ in range(50)]   # Uniform: offset + random 0..range
gauss = [max(0, 1000 + random.gauss(0, 300)) for _ in range(50)]  # Gaussian: offset + N(0,1) x deviation
for name, d in [("uniform", uniform), ("gaussian", gauss)]:
    print(f"{name:8s} mean {st.mean(d):6.0f}  min {min(d):6.0f}  max {max(d):6.0f}")
