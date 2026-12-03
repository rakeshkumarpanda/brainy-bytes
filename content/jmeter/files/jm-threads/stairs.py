# 1.1 Thread groups: shape the crowd of virtual users
# Example "stairs" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Concurrency Thread Group: target 6, ramp-up 6 s, 3 steps, hold 4 s
target, ramp, steps, hold = 6, 6, 3, 4
for t in range(0, ramp + hold, 1):
    if t >= ramp:
        level = target
    else:
        level = target * (t // (ramp // steps) + 1) // steps
    print(f"second {t}: {level} threads " + "#" * level)
