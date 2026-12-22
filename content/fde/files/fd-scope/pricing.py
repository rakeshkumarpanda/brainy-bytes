# 2.5 Scope, estimates and the statement of work
# Example "pricing" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The same 10 days of scope creep under four commercial models: who carries the cost
DAY_COST = 1200      # made up cost of one FDE day to the vendor
PLAN_DAYS = 40
CREEP = 10

models = {
    "Time and materials": lambda days: days * 1500,                 # customer pays a day rate for every day
    "Fixed fee": lambda days: 60000,                                 # price fixed whatever the days
    "Milestones (fixed per milestone)": lambda days: 60000,          # paid on each signed milestone
    "Outcome based": lambda days: 75000 if days <= 45 else 30000,    # bonus only if live by day 45 (made up)
}
for name, price in models.items():
    for days in (PLAN_DAYS, PLAN_DAYS + CREEP):
        margin = price(days) - days * DAY_COST
        print(f"{name:34s} {days} days  price {price(days):6,}  vendor margin {margin:7,}")
