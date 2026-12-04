# 2.1 Your first test plan: build it, debug it and run it for real
# Example "ramp" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Ramp-up: JMeter starts threads evenly over the ramp-up period
threads, ramp_s = 5, 5
for t in range(threads):
    print(f"thread {t + 1} starts at {t * ramp_s / threads:.1f} s")
