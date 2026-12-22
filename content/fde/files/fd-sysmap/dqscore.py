# 2.2 Mapping the customer’s systems and data
# Example "dqscore" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Score a sample on the five common data quality dimensions, each as a percent of rows that pass
import csv, io
from datetime import date

sample = """claim_id,policy_no,opened_at,amount,status,loaded_at
C1,P100,2026-03-02,1200,open,2026-03-06
C2,P101,2026-03-03,-50,paid,2026-03-06
C3,,2026-03-04,950,open,2026-03-06
C4,P103,2026-03-04,450,Open,2026-02-20
C1,P100,2026-03-02,1200,open,2026-03-06"""

rows = list(csv.DictReader(io.StringIO(sample)))
n = len(rows)
today = date(2026, 3, 6)
STATUS = {"open", "paid", "closed"}

completeness = sum(all(r[c] for c in r) for r in rows) / n
validity = sum(float(r["amount"]) >= 0 for r in rows) / n
uniqueness = len({r["claim_id"] for r in rows}) / n
consistency = sum(r["status"] in STATUS for r in rows) / n
timeliness = sum((today - date.fromisoformat(r["loaded_at"])).days <= 1 for r in rows) / n

for name, score in [("completeness", completeness), ("validity", validity), ("uniqueness", uniqueness),
                    ("consistency", consistency), ("timeliness", timeliness)]:
    print(f"{name:13s} {score:5.0%}  {'ok' if score >= 0.95 else 'ask the owner'}")
