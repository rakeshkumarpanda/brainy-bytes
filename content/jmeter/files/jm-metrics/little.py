# 2.1 The numbers that matter: response time, percentiles, throughput and Little's law
# Example "little" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Little's law for load tests: users N = throughput X x (response time R + think time Z)
def users_needed(x_per_s, r_s, z_s):
    return x_per_s * (r_s + z_s)

print("50 req/s, R 0.5 s, Z 4.5 s ->", users_needed(50, 0.5, 4.5), "users")
print("50 req/s, R 0.5 s, Z 0 s   ->", users_needed(50, 0.5, 0), "users")
# and the other way round: what throughput will 100 users give?
print("100 users, R 0.5 s, Z 4.5 s ->", 100 / (0.5 + 4.5), "req/s")
