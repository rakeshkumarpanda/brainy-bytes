# 1.3 Latency numbers, percentiles and estimation
# Example "fanout" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The tail at scale: a request waits for its slowest server.
q = 0.01                                  # one server is slow on 1 percent of requests
print("servers   plain   with a second try")
for n in (1, 10, 50, 100, 500):
    slow = 1 - (1 - q) ** n               # at least one of n answers is slow
    hedged = 1 - (1 - q * q) ** n         # slow only when two servers are slow together
    print(f"{n:7d}  {slow:6.1%}   {hedged:6.1%}")
