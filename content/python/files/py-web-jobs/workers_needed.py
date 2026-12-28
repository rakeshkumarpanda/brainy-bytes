# 1.4 Background jobs: BackgroundTasks, Celery and Django Tasks
# Example "workers_needed" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# How many workers does a queue need? A small simulation: jobs arrive at random moments, each takes a random time.
# No packages needed.
import heapq
import random

RATE, SECONDS_EACH, HOURS = 10, 0.5, 2                       # 10 jobs a second, half a second each on average


def simulate(workers, seed=4):
    rng = random.Random(seed)                                # the same jobs for every number of workers
    free = [0.0] * workers                                   # when each worker becomes free
    now, waits, end = 0.0, [], HOURS * 3600
    while now < end:
        now += rng.expovariate(RATE)                         # a random gap, 0.1 s on average
        start = max(now, heapq.heappop(free))
        waits.append(start - now)
        heapq.heappush(free, start + rng.expovariate(1 / SECONDS_EACH))
    waits.sort()
    late = max(free) - end                                   # how long after the last arrival the work goes on
    return sum(waits) / len(waits), waits[int(len(waits) * 0.95)], late


busy = RATE * SECONDS_EACH
print(f"busy workers on average: {RATE} x {SECONDS_EACH} = {busy:.0f}")
print(f"{'workers':>7}{'load':>7}{'mean wait':>12}{'95 of 100 wait less than':>27}{'backlog at the end':>21}")
for workers in (4, 5, 6, 7, 8, 12):
    mean, p95, late = simulate(workers)
    print(f"{workers:>7}{busy / workers:>7.0%}{mean:>10.2f} s{p95:>25.2f} s{late:>19.0f} s")
