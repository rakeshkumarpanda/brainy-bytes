# 2.2 Observability for Python web services: logs, metrics, traces, load
# Example "slo_burn" from the lesson.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>

# An error budget and an alarm that asks how fast it burns. Time runs in minutes, 100 requests per minute.
GOAL = 0.999                                               # 99.9 percent of 30 days must be good
PER_MINUTE = 100
MONTH = 30 * 24 * 60
budget = round(MONTH * PER_MINUTE * (1 - GOAL))
print(f"30 days, {MONTH * PER_MINUTE:,} requests, goal {GOAL:.1%}: {budget:,} may fail")


def burn(errors, now, window):
    """How many times faster than allowed the budget was used in the last minutes. 1.0 lasts exactly 30 days."""
    part = errors[max(0, now - window):now]
    return sum(part) / (len(part) * PER_MINUTE) / (1 - GOAL)


def watch(name, errors):
    first_fixed = first_burn = None
    for now in range(1, len(errors) + 1):
        if first_fixed is None and errors[now - 1] / PER_MINUTE > 0.05:             # the simple alarm: over 5 percent
            first_fixed = now
        long, short = burn(errors, now, 60), burn(errors, now, 5)
        if first_burn is None and long > 14.4 and short > 14.4:                     # 2 percent of the budget in an hour
            first_burn = now
    used = sum(errors)
    show = lambda m: "silent" if m is None else f"minute {m}"
    print(f"{name:34} {used:5} failed, {used / budget:6.1%} of the budget   simple: {show(first_fixed):10} burn rate: {show(first_burn)}")


hour = 60
watch("one bad minute, 8 percent", [0] * 100 + [8] + [0] * 139)
watch("4 percent for three hours", [0] * hour + [4] * 3 * hour)
watch("everything fails for 20 minutes", [0] * hour + [100] * 20 + [0] * 160)
