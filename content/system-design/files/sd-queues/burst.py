# 2.5 Queues and async work
# Example "burst" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A sale begins. Jobs arrive faster than the workers can do them, and later slower.
arrivals = [40, 40, 200, 200, 200, 40, 40, 40, 40, 40, 40, 40]     # jobs per minute, one number per minute
workers = 5
per_worker = 20                                                     # jobs one worker finishes in a minute
capacity = workers * per_worker

waiting = 0
print("minute  arrive  done  waiting  a new job waits")
for minute, new in enumerate(arrivals, 1):
    waiting += new
    done = min(waiting, capacity)
    waiting -= done
    print(f"{minute:6d}  {new:6d}  {done:4d}  {waiting:7d}  {waiting / capacity:9.1f} min")
