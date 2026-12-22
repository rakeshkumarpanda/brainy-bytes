# 2.2 Mapping the customer’s systems and data
# Example "invcheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Check a data inventory: every source needs an owner, an access path, a freshness and a sensitivity level
import json

inventory = json.loads("""[
  {"name": "claims", "system": "Claims system", "owner": "Claims IT", "access": "read replica",
   "format": "table", "rows": 2000000, "fresh_hours": 24, "sensitivity": "personal", "units": "GBP"},
  {"name": "policies", "system": "Policy system", "owner": "", "access": "api",
   "format": "json", "rows": 400000, "fresh_hours": 1, "sensitivity": "personal", "units": ""},
  {"name": "broker_quotes", "system": "Broker portal", "owner": "Broker team", "access": "ui only",
   "format": "screen", "rows": 0, "fresh_hours": 168, "sensitivity": "internal", "units": "GBP"}
]""")

REQUIRED = ["owner", "access", "sensitivity", "units"]
GOOD_ACCESS = {"api", "read replica", "file drop"}
for src in inventory:
    problems = [f"no {k}" for k in REQUIRED if not src[k]]
    if src["access"] not in GOOD_ACCESS:
        problems.append(f"access is {src['access']}")
    if src["fresh_hours"] > 48:
        problems.append(f"data is {src['fresh_hours']} hours old")
    print(f"{src['name']:14s} {'READY' if not problems else 'ASK: ' + ', '.join(problems)}")
