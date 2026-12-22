# 5.4 Infrastructure as code, pipelines and safe releases
# Example "windowfit" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Does the release, the checks AND a full rollback fit inside the change window the CAB approved?
from datetime import datetime, timedelta

window_start = datetime(2026, 3, 7, 1, 0)     # a made up Saturday window, 01:00 to 04:00
window_end = datetime(2026, 3, 7, 4, 0)
plan = [("Take a database backup", 25), ("Apply the infrastructure plan", 10), ("Deploy version 1.5.0", 15),
        ("Run smoke tests", 10), ("Watch the canary at 5 percent", 30), ("Go to 100 percent and watch", 30)]
rollback_minutes = 40          # measured in the staging rehearsal, not guessed
go_no_go_buffer = 15           # time to decide, with the customer, that it is going wrong

t = window_start
for task, minutes in plan:
    t += timedelta(minutes=minutes)
    print(f"{t:%H:%M}  done: {task}")
latest_safe_finish = window_end - timedelta(minutes=rollback_minutes + go_no_go_buffer)
print(f"Release ends at {t:%H:%M}. Last moment to decide on rollback: {latest_safe_finish:%H:%M}.")
print("Fits the window" if t <= latest_safe_finish else "Does NOT fit: cut scope or ask for a longer window")
