# 7.2 SLOs, incidents and postmortems
# Example "burnmath" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Where 14.4 comes from, and how long each rule needs. All times are in hours.
MONTH = 30 * 24
budget = 0.001                                      # the goal is 99.9 percent

rules = [("page", 1, 0.02), ("page", 6, 0.05), ("ticket", 72, 0.10)]       # kind, window, share of the budget
rates = []
for kind, window, share in rules:
    rate = share * MONTH / window
    rates.append((kind, window, rate))
    print(f"{kind:6s} {share:4.0%} of the budget in {window:2d} h: burn rate {rate:4.1f}, error rate {rate * budget:.2%}")

print("errors   burn   empty after   first alarm")
for errors in (1.0, 0.1, 0.02, 0.01, 0.003, 0.0005):
    burn = errors / budget
    empty = MONTH / burn
    first = min(((window * rate / burn, kind) for kind, window, rate in rates if burn >= rate), default=None)
    alarm = f"{first[1]} after {first[0] * 60:6.1f} min" if first else "never, and that is right"
    print(f"{errors:6.2%}  {burn:5.1f}   {empty:7.1f} h    {alarm}")
