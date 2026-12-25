# 2.1 Load balancers, proxies and gateways
# Program "choices.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# 1,000 requests are placed on 1,000 servers. How full is the fullest server?
import random

random.seed(7)
N = 1000

def fullest(choices):
    load = [0] * N
    for _ in range(N):
        looked_at = [random.randrange(N) for _ in range(choices)]
        best = min(looked_at, key=lambda s: load[s])      # the emptier one of those we looked at
        load[best] += 1
    return max(load), load.count(0)

print("look at   fullest server (20 runs)   idle servers")
for choices in (1, 2, 3):
    runs = [fullest(choices) for _ in range(20)]
    worst = [m for m, idle in runs]
    idle = sum(i for m, i in runs) / len(runs)
    print(f"{choices}         {min(worst)} to {max(worst)}                     {idle / N:.0%}")

# Now the balancer sees only an old picture of the load. It is renewed after every 100 requests.
def biggest_burst(rule):
    open_now = [0] * 20
    burst = 0
    for _ in range(50):
        seen, got = open_now[:], [0] * 20                 # the picture for the next 100 requests
        for _ in range(100):
            if rule == "least busy":
                s = min(range(20), key=lambda k: seen[k])
            else:
                a, b = random.sample(range(20), 2)
                s = a if seen[a] <= seen[b] else b
            got[s] += 1
        burst = max(burst, max(got))
        open_now = [n + g for n, g in zip(open_now, got)]
    return burst

print("20 servers, a fair burst would be 5 requests per server")
for rule in ("least busy", "two choices"):
    print(f"  {rule:12s} biggest burst on one server: {biggest_burst(rule)}")
