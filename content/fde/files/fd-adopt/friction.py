# 6.2 Adoption and change management
# Example "friction" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The weekly friction log: price each item in hours lost, then fill this week's fix budget
log = [
    # issue, users hit, minutes lost each time, times a week, days to fix
    ("Retype the claim number", 80, 1, 10, 1),
    ("Slow first answer", 120, 1, 15, 4),
    ("Answer cites the wrong policy page", 30, 6, 3, 3),
    ("Sign in again every hour", 200, 1, 4, 1),
    ("No export to the claims form", 60, 4, 5, 2),
]
BUDGET_DAYS = 3

priced = []
for issue, users, minutes, times, days in log:
    hours = users * minutes * times / 60
    priced.append((hours / days, hours, days, issue))
priced.sort(reverse=True)

used, chosen = 0, []
for per_day, hours, days, issue in priced:
    mark = ""
    if used + days <= BUDGET_DAYS:
        used += days
        chosen.append(issue)
        mark = "FIX THIS WEEK"
    print(f"{issue:36s} {hours:6.1f} h/week  {per_day:5.1f} h per day of work  {mark}")
print(f"Chosen {len(chosen)} items, {used} of {BUDGET_DAYS} days")
