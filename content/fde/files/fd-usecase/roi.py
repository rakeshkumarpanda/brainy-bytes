# 2.3 Choosing the use case and the business case
# Example "roi" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A business case with payback, then a sensitivity table: move each input 30 percent and see the payback move
BASE = {"tasks": 4000, "minutes": 10, "rate": 40, "error_pct": 2, "error_cost": 50, "build": 120000, "run": 3000}

def payback(tasks, minutes, rate, error_pct, error_cost, build, run):
    saving = tasks * minutes / 60 * rate + tasks * error_pct / 100 * error_cost
    net = saving - run
    return build / net if net > 0 else float("inf")

base = payback(**BASE)
print(f"Base case pays back in {base:.1f} months")
print(f"{'input':11s} {'-30%':>7s} {'+30%':>7s}")
for key in BASE:
    low = payback(**{**BASE, key: BASE[key] * 0.7})
    high = payback(**{**BASE, key: BASE[key] * 1.3})
    print(f"{key:11s} {low:7.1f} {high:7.1f}")
