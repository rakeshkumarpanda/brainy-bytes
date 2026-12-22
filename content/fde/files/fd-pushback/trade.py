# 1.5 Saying no, negotiation and expectations
# Example "trade" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Too much work for the days left: score four ways to answer, on delivery risk and on trust
days_left, committed, new_ask = 9, 7, 6     # the DesignGurus case: 13 days of work into 9

def option(name, work, window, base):
    risk = max(0, work - window) / window     # share of the window you would overrun
    trust = max(0, base - round(10 * risk))   # a broken promise costs trust later
    return name, work, window, risk, trust

options = [
    option("Yes to everything by the date", committed + new_ask, days_left, 9),
    option("Committed work now, new ask in phase 2", committed, days_left, 8),
    option("Everything, but move the date", committed + new_ask, committed + new_ask, 6),
    option("Everything by the date, skip tests and review", round((committed + new_ask) * 0.7), days_left, 3),
]
print(f"Demand {committed + new_ask} days, capacity {days_left} days, overload {committed + new_ask - days_left} days")
for name, work, window, risk, trust in options:
    print(f"{name:46s} work {work:2d} in {window:2d} days  risk {risk:4.0%}  trust {trust}/10")
best = max(options, key=lambda o: (o[4], -o[3]))
print("Offer first:", best[0])
