# 7.2 SLOs, incidents and postmortems
# Program "alerts.py" from the lesson, from the Brainy Bytes System Design subject.
# It needs real servers: see the setup steps in the chapter. Postgres programs read SD_PG_DSN,
# Redis programs read SD_REDIS_URL and socket programs read SD_HTTP_PORT, each with a local default.

# Thirty days of a shop, minute by minute, and four ways to raise an alarm. The goal is 99.9 percent.
import random

random.seed(11)
MINUTES, PER_MINUTE, BUDGET = 30 * 24 * 60, 1000, 0.001
rate = [0.0002] * MINUTES                                          # the usual share of failures
for _ in range(60):                                                # sixty short hiccups that heal by themselves
    rate[random.randrange(MINUTES)] = 0.03
troubles = {"outage": (10_000, 10, 1.0), "bad release": (20_000, 90, 0.02), "slow leak": (30_000, 4000, 0.0025)}
for start, length, share in troubles.values():
    for m in range(start, start + length):
        rate[m] = share

total = [0]
for r in rate:
    total.append(total[-1] + r * PER_MINUTE)
spent = total[-1] / (MINUTES * PER_MINUTE * BUDGET)
print(f"budget used in the month: {spent:.0%}")


def burn(minute, window):                                          # how many times too fast, over the last window
    a = max(0, minute + 1 - window)
    return (total[minute + 1] - total[a]) / (window * PER_MINUTE) / BUDGET


def pair(minute, long, short, limit):                              # both windows must agree
    return burn(minute, long) >= limit and burn(minute, short) >= limit


rules = {
    "5 min over the goal": lambda m: burn(m, 5) >= 1,
    "36 h over the goal ": lambda m: burn(m, 36 * 60) >= 1,
    "1 h at 14.4        ": lambda m: burn(m, 60) >= 14.4,
    "two pairs that page": lambda m: pair(m, 60, 5, 14.4) or pair(m, 360, 30, 6),
    "3 day pair, ticket ": lambda m: pair(m, 4320, 360, 1),
}
print("rule                 alarms  false   " + "   ".join(f"{name:>17s}" for name in troubles))
for name, rule in rules.items():
    starts, on = [], False
    ends = {}
    for m in range(MINUTES):
        now = rule(m)
        if now and not on:
            starts.append(m)
        if on and not now:
            ends[starts[-1]] = m
        on = now
    cells, true = [], set()
    for start, length, _ in troubles.values():
        hit = [s for s in starts if start <= s < start + length]
        true.update(s for s in starts if start <= s < start + length + 60)
        if hit:
            quiet = max(0, ends.get(hit[0], MINUTES) - start - length)
            cells.append(f"{hit[0] - start + 1:4d} min, +{quiet:4d}")
        else:
            cells.append("missed")
    print(f"{name}  {len(starts):5d}  {len(starts) - len(true):5d}   " + "   ".join(f"{c:>17s}" for c in cells))
