# 1.1 What happens when you open a link
# Example "pool" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A web server with a fixed pool of workers. Each request needs one worker for some milliseconds.
# Requests that find every worker busy wait in the backlog.
workers = 2
arrivals = [0, 0, 10, 20, 20, 30]        # ms when each request arrives
service = 50                             # ms each request holds a worker

free_at = [0] * workers                  # when each worker is next free
for i, t in enumerate(arrivals):
    w = min(range(workers), key=lambda k: free_at[k])
    start = max(t, free_at[w])
    free_at[w] = start + service
    wait = start - t
    print(f"request {i + 1}: arrives {t:3d} ms, worker {w + 1}, waits {wait:3d} ms, done at {start + service:3d} ms")
print("last answer at", max(free_at), "ms")
