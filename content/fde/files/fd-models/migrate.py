# 3.5 Model choice, cost and model change
# Example "migrate" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Re-qualify a candidate model before the pinned one retires: the same acceptance suite,
# case by case, plus cost and latency guards, and the date by which work must start.
from datetime import date, timedelta

PINNED = {"name": "model-x-2025-10", "retires": date(2027, 3, 1)}
SUITE = {"c1": "pass", "c2": "pass", "c3": "pass", "c4": "fail", "c5": "pass", "c6": "pass"}
CANDIDATE = {"c1": "pass", "c2": "fail", "c3": "pass", "c4": "pass", "c5": "pass", "c6": "pass"}
GUARDS = {"pass_rate": (0.80, 5 / 6), "p95_seconds": (4.0, 3.1), "cost_per_task": (0.010, 0.0085)}
PHASES = [("run suite and fix prompts", 10), ("shadow on real traffic", 14), ("canary to 10 percent", 7)]

regressions = [c for c in SUITE if SUITE[c] == "pass" and CANDIDATE[c] == "fail"]
fixed = [c for c in SUITE if SUITE[c] == "fail" and CANDIDATE[c] == "pass"]
print("newly failing cases:", regressions, " newly passing:", fixed)
for name, (limit, value) in GUARDS.items():
    ok = value >= limit if name == "pass_rate" else value <= limit
    print(f"{name:14s} limit {limit:<6} candidate {value:.4f}  {'ok' if ok else 'BLOCK'}")

days_needed = sum(d for _, d in PHASES) + 14          # plus two weeks of buffer
start_by = PINNED["retires"] - timedelta(days=days_needed)
print(f"{PINNED['name']} retires {PINNED['retires']}, work needs {days_needed} days, start by {start_by}")
print("customer notice: send the plan and the eval results before the shadow phase starts")
