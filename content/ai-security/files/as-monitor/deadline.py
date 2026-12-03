# 2.1 Monitoring and AI incident response
# Example "deadline" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# EU AI Act Article 73: latest reporting deadline for a serious incident, counted from when the provider becomes aware
from datetime import date, timedelta

DAYS = {"default": 15, "death": 10, "widespread or critical infrastructure": 2}

def report_by(aware, kind):
    return aware + timedelta(days=DAYS[kind])

aware = date(2026, 12, 3)
for kind in DAYS:
    print(kind.ljust(38), report_by(aware, kind))
