# 1.1 Ethics, law and authorisation: testing only what you are allowed to
# Example "disclosure_dates" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Coordinated disclosure: when does the 90 day clock end, and when may details be published?
from datetime import date, timedelta

def plan(reported, fixed=None, days=90, grace=30):
    deadline = reported + timedelta(days=days)
    if fixed and fixed <= deadline:
        publish = fixed + timedelta(days=grace)      # give users time to install the fix
        return deadline, min(publish, deadline + timedelta(days=grace)), "fixed in time"
    return deadline, deadline, "not fixed by the deadline"

for reported, fixed in [(date(2026, 1, 5), date(2026, 2, 20)), (date(2026, 3, 1), None)]:
    d, p, why = plan(reported, fixed)
    print(f"reported {reported}  deadline {d}  publish on {p}  ({why})")
