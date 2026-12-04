# 1.1 What performance testing is and why it matters
# Example "wait" from the lesson.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.

# How long does a shopper wait when a server is busy? A tiny model of one checkout counter.
work_ms = 40                      # time to serve one request when nobody else is waiting
for waiting in [0, 5, 20, 100]:   # requests already in the line
    wait = work_ms * (waiting + 1)
    print(f"{waiting:3d} in line -> this request takes {wait:5d} ms")
