# 1.4 Stakeholders, champions and hard conversations
# Example "raci" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A RACI validator: every task needs exactly one Accountable, at least one Responsible, and every person a task
import csv, io

SHEET = """task,Priya,Sam,Dr Lee,IT security,FDE
Define the success measure,A,C,R,,C
Approve data access,I,,A,R,C
Run the weekly user test,,R,A,,R
Own support after go live,,,,,
Approve the firewall change,,,,A,R
Sign off the evals,A,C,A,,R
"""

rows = list(csv.DictReader(io.StringIO(SHEET)))
people = [p for p in rows[0] if p != "task"]
busy = set()
for row in rows:
    roles = {p: row[p] for p in people if row[p]}
    busy.update(roles)
    accountable = [p for p, r in roles.items() if r == "A"]
    responsible = [p for p, r in roles.items() if r == "R"]
    if len(accountable) != 1:
        print(f"PROBLEM {row['task']}: {len(accountable)} Accountable {accountable}")
    elif not responsible:
        print(f"PROBLEM {row['task']}: nobody is Responsible")
    else:
        print(f"ok      {row['task']}: A = {accountable[0]}")
for p in people:
    if p not in busy:
        print(f"PERSON  {p} has no task at all")
