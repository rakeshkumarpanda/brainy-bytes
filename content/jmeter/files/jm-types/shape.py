# 1.2 Kinds of performance tests: load, stress, spike, soak and more
# Example "shape" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Write the load shape of a stress test as steps: (users, minutes to hold)
steps = [(100, 10), (150, 10), (200, 10), (250, 10)]
t = 0
for users, hold in steps:
    print(f"minute {t:3d} to {t + hold:3d}: {users} users")
    t += hold
print("total minutes:", t)
