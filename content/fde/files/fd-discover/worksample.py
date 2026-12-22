# 2.1 Customer discovery and shadowing
# Example "worksample" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Work sampling: glance at the team at random moments and count what each person is doing.
# The share of glances spent on a task estimates the share of time spent on it, with a margin of error.
import math
import random

rng = random.Random(7)  # seeded so the made up observations are the same every run
TASKS = ["retype forms", "chase claims", "check policy", "other work"]
TRUE_SHARE = [0.30, 0.10, 0.15, 0.45]  # hidden truth for this made up team

glances = [rng.choices(TASKS, weights=TRUE_SHARE)[0] for _ in range(400)]
n = len(glances)
for task in TASKS:
    p = glances.count(task) / n
    margin = 1.96 * math.sqrt(p * (1 - p) / n)  # 95 percent margin for a share
    print(f"{task:13s} {p:6.1%}  plus or minus {margin:5.1%}")

p = glances.count("retype forms") / n
hours = p * 12 * 37.5
print(f"Baseline: about {hours:.0f} of the team's 450 hours a week go on retyping forms")
