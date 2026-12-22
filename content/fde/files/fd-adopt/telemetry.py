# 6.2 Adoption and change management
# Example "telemetry" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Usage telemetry: turn raw events into the adoption numbers a sponsor can trust
from collections import defaultdict

ELIGIBLE = 12  # made up team of 12 claims handlers
events = [  # (week, user, event)
    (1, "u1", "open"), (1, "u1", "task_done"), (1, "u2", "open"), (1, "u3", "open"), (1, "u3", "task_done"),
    (1, "u4", "open"), (1, "u5", "open"), (1, "u6", "open"), (1, "u6", "task_done"),
    (2, "u1", "open"), (2, "u1", "task_done"), (2, "u3", "open"), (2, "u3", "task_done"), (2, "u7", "open"),
    (2, "u6", "open"), (2, "u6", "override"),
    (3, "u1", "open"), (3, "u1", "task_done"), (3, "u3", "open"), (3, "u3", "task_done"), (3, "u6", "task_done"),
    (3, "u7", "open"), (3, "u7", "task_done"), (3, "u8", "open"),
]

active = defaultdict(set)
done = defaultdict(set)
overrides = defaultdict(int)
for week, user, ev in events:
    active[week].add(user)
    if ev == "task_done":
        done[week].add(user)
    if ev == "override":
        overrides[week] += 1

ever = set()
for week in sorted(active):
    ever |= active[week]
    print(f"week {week}: activated {len(ever):2d}/{ELIGIBLE}  weekly active {len(active[week]):2d}"
          f"  finished a task {len(done[week]):2d} ({len(done[week]) / ELIGIBLE:.0%})  overrides {overrides[week]}")

cohort = active[1]
kept = cohort & active[3]
print(f"week 1 cohort still active in week 3: {len(kept)}/{len(cohort)} = {len(kept) / len(cohort):.0%}")
