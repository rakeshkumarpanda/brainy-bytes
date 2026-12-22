# 1.5 Saying no, negotiation and expectations
# Example "creq" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A change request log: each new ask gets days, a cost and what it pushes out, then the account owner decides
DAY_RATE = 1_000    # a made up planning rate in dollars per FDE day, not a real price
log = [  # (ask, days, helps other customers, in the signed scope)
    ("Add motor claims to triage", 6, True, False),
    ("Build a custom Excel export for one manager", 3, False, False),
    ("Fix the date bug in the triage screen", 1, True, True),
]

for ask, days, general, in_scope in log:
    if in_scope:
        verdict = "in scope, do it"
    elif general:
        verdict = f"change request: +{days} days, {days * DAY_RATE:,} dollars, or swap for equal work"
    else:
        verdict = "suggest their own team or a template, unless the account owner agrees a quote"
    print(f"{ask:45s} -> {verdict}")
