# 1.2 The engagement life cycle
# Example "accounts" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Running several accounts: split a 40 hour week by stage, and print the account plan line for each
STAGE_HOURS = {"scope": 16, "validate": 12, "deliver": 14, "value review": 4}   # a made up planning guide

accounts = [  # (account, stage, next use case candidate, renewal month)
    ("Made up insurer", "deliver", "fraud triage", "2026-09"),
    ("Made up hospital", "scope", "discharge letters", "2027-01"),
    ("Made up retailer", "value review", "stock forecasts", "2026-06"),
]

want = {name: STAGE_HOURS[stage] for name, stage, _, _ in accounts}
total = sum(want.values())
scale = min(1.0, 40 / total)     # never plan more than 40 hours
for name, stage, nxt, renew in accounts:
    hours = round(want[name] * scale, 1)
    print(f"{name:17s} {stage:12s} {hours:5.1f} h  next: {nxt:17s} renewal {renew}")
print(f"Asked for {total} hours, planned {min(total, 40)}" + ("" if total <= 40 else ", so every account was scaled down"))
