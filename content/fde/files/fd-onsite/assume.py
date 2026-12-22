# 1.3 Onsite, travel and ambiguity
# Example "assume" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# An assumptions log: every guess you make onsite gets a status, an owner and a date. Print the stale open ones.
from datetime import date

LOG = [  # (assumption, status, who can confirm, date written)
    ("Dates in the export are in UTC", "confirmed", "Data team", date(2026, 3, 2)),
    ("A late discharge means after 11am", "open", "Ward manager", date(2026, 3, 3)),
    ("Only day shift nurses use the planner", "wrong", "Head nurse", date(2026, 3, 3)),
    ("The bed table updates every 15 minutes", "open", "IT platform team", date(2026, 3, 9)),
    ("We may keep test data for 30 days", "open", "Privacy officer", date(2026, 3, 1)),
]

def stale(log, today, days):
    rows = []
    for text, status, owner, written in log:
        age = (today - written).days
        if status == "open" and age > days:
            rows.append((age, text, owner))
    return sorted(rows, reverse=True)

today = date(2026, 3, 12)
counts = {}
for _, status, _, _ in LOG:
    counts[status] = counts.get(status, 0) + 1
print("Status counts:", counts)
print("Open for more than 5 days, chase these first:")
for age, text, owner in stale(LOG, today, 5):
    print(f"  {age:2d} days  {text}  (ask: {owner})")
