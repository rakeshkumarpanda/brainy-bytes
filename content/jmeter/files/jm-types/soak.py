# 1.2 Kinds of performance tests: load, stress, spike, soak and more
# Example "soak" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Memory readings every hour during a soak test, in MB. Is it leaking?
mem = [512, 540, 566, 590, 617, 641, 668, 693]
growth = [b - a for a, b in zip(mem, mem[1:])]
print("growth per hour:", growth)
avg = sum(growth) / len(growth)
print(f"average growth {avg:.1f} MB per hour")
print("hours until 2048 MB:", round((2048 - mem[-1]) / avg, 1))
