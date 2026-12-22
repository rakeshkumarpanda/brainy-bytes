# 5.2 AWS, Azure and GCP for FDEs
# Example "budgetwatch" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A budget alert does not stop spending. This shows when each alert fires as made up daily costs add up.
BUDGET = 5_000
THRESHOLDS = [50, 80, 100]          # percent of the monthly budget
daily = [120] * 10 + [300] * 10 + [150] * 10   # a load test in the middle of the month

spent, fired = 0, set()
for day, cost in enumerate(daily, start=1):
    spent += cost
    for pct in THRESHOLDS:
        if pct not in fired and spent >= BUDGET * pct / 100:
            fired.add(pct)
            print(f"day {day:2d}: spent {spent:5,d} dollars, alert at {pct} percent sent to the owner and the customer")
print(f"month end: {spent:,d} dollars, {spent - BUDGET:+,d} against the budget")
print("Nothing was switched off. Only an action you wire to the alert, or a hard quota, stops the spend.")
