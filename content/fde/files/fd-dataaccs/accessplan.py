# 4.5 Getting safe access to customer data
# Example "accessplan" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Day one access plan: every request has a named owner, a reason and an expiry, and a dated escalation ladder
from datetime import date, timedelta

TODAY = date(2026, 3, 16)          # a made up Monday, day 10 of the engagement
LADDER = [(3, "polite reminder to the owner"), (7, "ask your customer sponsor to nudge"),
          (12, "raise it in the weekly steering meeting"), (20, "written risk note: the date moves")]

requests_ = [
    # (what, owner, filed, approved, days of access asked for)
    ("Read only role on the claims replica", "Data owner, claims", date(2026, 3, 9), date(2026, 3, 12), 30),
    ("Masked extract of 10,000 claims for dev", "Privacy office", date(2026, 3, 9), None, 60),
    ("Firewall rule from the FDE subnet to the replica", "Network team", date(2026, 3, 2), None, 90),
    ("Service account for the nightly job", "Identity team", date(2026, 3, 13), None, 90),
]

def next_step(days_waiting):
    step = "wait, it is early"
    for limit, action in LADDER:
        if days_waiting >= limit:
            step = action
    return step

for what, owner, filed, approved, days in requests_:
    if approved:
        ends = approved + timedelta(days=days)
        print(f"GRANTED  {what}\n         owner {owner}, expires {ends}, review {ends - timedelta(days=7)}")
    else:
        waiting = (TODAY - filed).days
        print(f"WAITING  {what}\n         owner {owner}, {waiting} days, next: {next_step(waiting)}")
print("Meanwhile: build on synthetic data that has the same columns and types.")
