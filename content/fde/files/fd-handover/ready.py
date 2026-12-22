# 6.1 Handover, training and hypercare
# Example "ready" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Handover readiness: read the handover file and list what still blocks sign off
import json
from datetime import date

HANDOVER = """
{
  "system": "Claims assistant (a made up insurer)",
  "exit_date": "2026-03-27",
  "runbook": {"exists": true, "last_used_by_customer": "2026-03-10"},
  "restore_drill": "2025-11-20",
  "owners": {"app": "Priya", "prompts": "Sam", "eval suite": null, "on call": "Omar"},
  "credentials_rotated": false,
  "fde_accounts_open": ["vpn", "cloud console", "repo admin"]
}
"""

def readiness(h):
    exit_day = date.fromisoformat(h["exit_date"])
    problems = []
    if not h["runbook"]["exists"] or not h["runbook"]["last_used_by_customer"]:
        problems.append("runbook missing or never used by the customer team")
    days = (exit_day - date.fromisoformat(h["restore_drill"])).days
    if days > 90:
        problems.append(f"last restore drill was {days} days before exit, limit is 90")
    for area, person in h["owners"].items():
        if not person:
            problems.append(f"no named owner for: {area}")
    if not h["credentials_rotated"]:
        problems.append("shared credentials not rotated since the FDE had them")
    for acct in h["fde_accounts_open"]:
        problems.append(f"FDE access still open: {acct}")
    return problems

h = json.loads(HANDOVER)
found = readiness(h)
print(h["system"], "exit", h["exit_date"])
for p in found:
    print("  BLOCKS:", p)
print("Ready to sign off" if not found else f"{len(found)} items block sign off")
