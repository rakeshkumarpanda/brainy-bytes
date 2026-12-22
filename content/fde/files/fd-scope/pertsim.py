# 2.5 Scope, estimates and the statement of work
# Example "pertsim" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# PERT for each task, the critical path, then a seeded Monte Carlo run for P50 and P90 finish days
import random

tasks = [  # (name, best, likely, worst, comes after)
    ("Access and setup", 3, 5, 15, []),
    ("Form reader", 4, 6, 12, ["Access and setup"]),
    ("Policy lookup", 2, 3, 8, ["Access and setup"]),
    ("Review screen", 3, 4, 7, ["Form reader", "Policy lookup"]),
    ("Acceptance tests", 2, 3, 6, ["Review screen"]),
]

def finish(duration):
    end = {}
    for name, best, likely, worst, after in tasks:
        end[name] = max((end[a] for a in after), default=0) + duration(best, likely, worst)
    return max(end.values())

for name, b, m, w, _ in tasks:
    print(f"{name:17s} E = {(b + 4 * m + w) / 6:4.1f}  sd = {(w - b) / 6:3.1f}")
print(f"Critical path, expected days: {finish(lambda b, m, w: (b + 4 * m + w) / 6):.1f}")
print(f"Sum of likely on that path:   {finish(lambda b, m, w: m)}")

rng = random.Random(7)
ends = sorted(finish(lambda b, m, w: rng.triangular(b, w, m)) for _ in range(1000))
print(f"P50 = day {ends[500]:.0f}, P90 = day {ends[900]:.0f}")
