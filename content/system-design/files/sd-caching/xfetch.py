# 2.2 Caching patterns and failures
# Program "xfetch.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Renewing early by chance. Each reader throws a die, and the closer the end, the more likely it renews.
import math
import random

random.seed(4)
delta = 0.5                      # seconds it takes to build the page
per_second = 100                 # readers per second

def first_renewal(beta):
    t = -10.0                    # seconds before the expiry at 0
    while t < 0:
        if t - delta * beta * math.log(random.random()) >= 0:      # the rule of XFetch
            return -t
        t += 1 / per_second
    return 0.0

for beta in (0.5, 1, 2):
    early = [first_renewal(beta) for _ in range(500)]
    late = sum(e < delta for e in early) / len(early)
    print(f"beta {beta}: first renewal {sum(early) / len(early):.1f} s before the end on average, too late in {late:.0%} of the cases")
