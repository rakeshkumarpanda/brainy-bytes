# 2.3 CDNs and the edge
# Program "tiers.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 100 edge cities, one origin. A page lives 60 seconds at the edge. How often is the origin asked?
import random

random.seed(3)
CITIES, LIFE, HOUR = 100, 60, 3600

def one_hour(readers_per_second, shield):
    edge = [-LIFE] * CITIES                          # when each city got its copy
    middle = -LIFE                                   # when the shield got its copy
    origin = edge_hits = reads = 0
    for second in range(HOUR):
        for _ in range(readers_per_second):
            reads += 1
            city = random.randrange(CITIES)
            if second - edge[city] < LIFE:
                edge_hits += 1
                continue
            if shield and second - middle < LIFE:
                edge[city] = second                  # filled from the shield, the origin sleeps
                continue
            origin += 1
            middle = edge[city] = second
    return edge_hits / reads, origin

print("readers/s   edge hit rate   origin without shield   origin with shield")
for rate in (1, 10, 100):
    hit, alone = one_hour(rate, False)
    _, behind = one_hour(rate, True)
    print(f"{rate:9d}   {hit:12.0%}   {alone:21,d}   {behind:18d}")
