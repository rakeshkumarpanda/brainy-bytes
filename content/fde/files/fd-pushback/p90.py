# 1.5 Saying no, negotiation and expectations
# Example "p90" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Dates with confidence: simulate a plan 2,000 times from low, likely and high estimates, read P50 and P90
import random

random.seed(7)   # fixed seed so the output is the same every run
TASKS = [  # (task, low, likely, high) in working days, made up
    ("Connect to the claims database", 2, 3, 6),
    ("Build the triage prompt and evals", 3, 4, 8),
    ("Security review fixes", 1, 2, 5),
    ("User testing and fixes", 2, 3, 4),
]

def one_run():
    return sum(random.triangular(low, high, likely) for _, low, likely, high in TASKS)

runs = sorted(one_run() for _ in range(2000))
p50 = runs[len(runs) // 2]
p90 = runs[int(len(runs) * 0.9)]
print(f"Sum of likely estimates: {sum(t[2] for t in TASKS)} days")
print(f"P50: {p50:.1f} days (half the runs finish by then)")
print(f"P90: {p90:.1f} days (9 runs in 10 finish by then)")
print(f"Say: most likely about {round(p50)} days, and we commit to {round(p90 + 0.5)} working days.")
