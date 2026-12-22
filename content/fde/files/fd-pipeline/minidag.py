# 4.7 Data pipelines for FDEs
# Example "minidag" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A tiny scheduler like Airflow: tasks, dependencies, retries, a logical date, and a backfill over three days
from datetime import date, timedelta
from graphlib import TopologicalSorter

warehouse = {}                       # partition (day) -> rows, so a rerun overwrites instead of adding
attempts = {}

def extract(day):
    key = ("extract", day)
    attempts[key] = attempts.get(key, 0) + 1
    if day == date(2026, 3, 2) and attempts[key] < 3:      # the source API fails twice for one day
        raise ConnectionError("source API timed out")
    return [f"claim-{day:%m%d}-{i}" for i in range(3)]

def load(day, rows):
    warehouse[day] = rows            # overwrite the day's partition: idempotent

def quality(day):
    assert len(warehouse[day]) > 0, "no rows loaded"

DAG = {"extract": set(), "load": {"extract"}, "quality": {"load"}}

def run(day, retries=3):
    out = {}
    for task in TopologicalSorter(DAG).static_order():
        for attempt in range(1, retries + 1):
            try:
                if task == "extract":
                    out["rows"] = extract(day)
                elif task == "load":
                    load(day, out["rows"])
                else:
                    quality(day)
                print(f"  {day} {task:8s} ok (try {attempt})")
                break
            except Exception as e:
                print(f"  {day} {task:8s} failed (try {attempt}): {e}")
        else:
            print(f"  {day} stopped: {task} failed {retries} times, later tasks do not run")
            return False
    return True

start = date(2026, 3, 1)
for i in range(3):                    # a backfill: one run per logical date
    run(start + timedelta(days=i))
run(start)                            # rerun one day: same partition, same rows
print("partitions:", {str(d): len(r) for d, r in warehouse.items()}, "total rows", sum(map(len, warehouse.values())))
