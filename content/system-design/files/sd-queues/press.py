# 2.5 Queues and async work
# Example "press" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Too much work, for ever. A queue without a limit against a queue with one.
def run(limit, seconds=60, arrive=12, capacity=10, patience=5):
    queue, late, good, refused = [], 0, 0, 0
    for now in range(seconds):
        for _ in range(arrive):
            if limit and len(queue) >= limit:
                refused += 1                      # an honest and immediate no
            else:
                queue.append(now)                 # remember when it came
        for came in queue[:capacity]:
            if now - came <= patience:
                good += 1
            else:
                late += 1                         # work for somebody who has left
        del queue[:capacity]
    return good, late, refused, len(queue)

print("limit    in time   too late   refused   still waiting")
for limit in (0, 200, 50, 10):
    print(f"{limit or 'none':>5}  {run(limit)[0]:8d} {run(limit)[1]:10d} {run(limit)[2]:9d} {run(limit)[3]:15d}")
