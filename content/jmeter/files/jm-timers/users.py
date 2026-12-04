# 2.2 Timers: think time, pacing and target rates
# Example "users" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How many users do you need for a target rate with realistic think time? (Little's law)
target_rps = 20          # requests per second you must reach
think_s, resp_s = 3.0, 0.5
users = target_rps * (think_s + resp_s)
print("users needed:", users)
