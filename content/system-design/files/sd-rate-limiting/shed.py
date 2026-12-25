# 2.6 Rate limiting and load shedding
# Example "shed" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A server that can do 100 requests per second. Three kinds of requests, and the load grows.
CAPACITY = 100
kinds = [("pay", 20), ("browse", 50), ("report", 30)]          # requests per second on a normal day

def blind(load):
    total = sum(n for _, n in load)
    share = min(1, CAPACITY / total)                            # everybody loses the same part
    return [round(n * share) for _, n in load]

def by_importance(load):
    left, served = CAPACITY, []
    for _, n in load:                                           # the list is sorted, the most important first
        now = min(n, left)
        served.append(now)
        left -= now
    return served

print("load   wanted pay/browse/report   refuse blindly   refuse the least important")
for times in (1, 1.5, 2, 4):
    load = [(kind, round(n * times)) for kind, n in kinds]
    wanted = [n for _, n in load]
    print(f"x{times:<4}  {str(wanted):26s} {str(blind(load)):16s} {by_importance(load)}")
