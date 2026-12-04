# 1.2 A tour of the JMeter GUI: elements, order and scope
# Example "timers" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Timers are cumulative: every timer in scope adds its delay before the sampler
timers_ms = {"Constant Timer": 1000, "Uniform Random Timer (this time)": 230}
total = sum(timers_ms.values())
print("delay before the request:", total, "ms")
