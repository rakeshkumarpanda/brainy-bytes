# 6.1 Handover, training and hypercare
# Example "aiowner" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Who owns the AI parts after the FDE leaves, and which re-evals are due
from datetime import date, timedelta

TODAY = date(2026, 6, 1)
artifacts = [
    # name, owner, last eval, cadence in days, pinned model
    ("answer prompt v7",       "Sam",  date(2026, 5, 20), 30, "model-a-2026-01"),
    ("router prompt v3",       None,   date(2026, 3, 2),  30, "model-a-2026-01"),
    ("golden eval set (400)",  "Sam",  date(2026, 4, 1),  90, None),
    ("judge prompt v2",        "Priya", date(2026, 1, 10), 90, "model-b-2025-11"),
]
model_changes = {"model-b-2025-11": date(2026, 7, 1)}  # the provider retires this version

for name, owner, last, cadence, model in artifacts:
    due = last + timedelta(days=cadence)
    flags = []
    if owner is None:
        flags.append("NO OWNER")
    if due < TODAY:
        flags.append(f"re-eval overdue since {due}")
    if model in model_changes:
        flags.append(f"model retires {model_changes[model]}, re-run the suite on a candidate first")
    print(f"{name:22s} owner={str(owner):5s} next={due}  {'; '.join(flags) or 'ok'}")
