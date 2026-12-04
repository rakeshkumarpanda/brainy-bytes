# 2.2 Timers: think time, pacing and target rates
# Example "rate" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# A closed workload: rate = users x 1000 / (think time + response time)
users = 50
for think in [0, 1000, 3000, 5000]:
    for resp in [200, 1000]:
        rate = users * 1000 / (think + resp)
        print(f"think {think:4d} ms, response {resp:4d} ms -> {rate:6.1f} requests per second")
