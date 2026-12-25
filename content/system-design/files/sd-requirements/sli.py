# 1.4 Requirements, availability and scalability
# Example "sli" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# One week of a checkout service. For each day: all requests, failed requests, and answers slower than 300 ms.
week = {
    "Mon": (1_000_000, 180, 120), "Tue": (1_000_000, 150, 100), "Wed": (1_000_000, 210, 190),
    "Thu": (1_000_000, 2_600, 500), "Fri": (1_000_000, 200, 150), "Sat": (1_000_000, 110, 90),
    "Sun": (1_000_000, 170, 130),
}
slo = 0.999                                       # 99.9 percent of requests must be good

total = sum(day[0] for day in week.values())
budget = total * (1 - slo)                        # bad requests we may have in this week
print(f"budget for the week: {budget:,.0f} bad requests out of {total:,}")
used = 0
for name, (requests, failed, slow) in week.items():
    bad = failed + slow
    used += bad
    print(f"{name}  SLI {1 - bad / requests:.3%}   used {bad / budget:5.1%} today, {used / budget:6.1%} so far")
print(f"SLI of the week {1 - used / total:.3%}, budget left {budget - used:,.0f} requests")
