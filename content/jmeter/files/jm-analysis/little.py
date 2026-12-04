# 1.1 Analysing results and finding bottlenecks
# Example "little" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# Little's Law on the real knee runs: users = throughput x (response time + think time)
runs = [(1, 10.8, 92), (2, 21.3, 93), (4, 39.3, 101), (8, 39.4, 201), (16, 39.3, 398)]
for users, x, r_ms in runs:
    busy = x * r_ms / 1000            # how many users are inside the system on average
    print(f"{users:>2} users  X={x:>5}/s  R={r_ms:>3} ms   X*R = {busy:5.2f}")
print("The product matches the users each time, so the numbers are honest.")
