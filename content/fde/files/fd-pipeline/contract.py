# 4.7 Data pipelines for FDEs
# Example "contract" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A data contract checked on every batch, and lineage that walks from a bad number back to its sources
from datetime import datetime

CONTRACT = {
    "claim_id": {"type": int, "required": True},
    "amount": {"type": float, "required": True, "min": 0},
    "status": {"type": str, "required": True, "allowed": {"paid", "pending", "rejected"}},
    "submitted_at": {"type": str, "required": True, "after": "2000-01-01"},
}

def check(batch, loaded_at, now, max_hours=24):
    problems = []
    if (now - loaded_at).total_seconds() / 3600 > max_hours:
        problems.append(f"stale: loaded {loaded_at:%Y-%m-%d %H:%M}, freshness promise {max_hours}h")
    for col in CONTRACT:
        if col not in batch[0]:
            problems.append(f"schema: column {col} is missing (was it renamed?)")
    for i, row in enumerate(batch):
        for col, rule in CONTRACT.items():
            v = row.get(col)
            if v is None:
                if rule["required"] and col in batch[0]:
                    problems.append(f"row {i}: {col} is null")
                continue
            if not isinstance(v, rule["type"]):
                problems.append(f"row {i}: {col} should be {rule['type'].__name__}, got {type(v).__name__} {v!r}")
            elif "min" in rule and v < rule["min"]:
                problems.append(f"row {i}: {col} {v} is below {rule['min']}")
            elif "allowed" in rule and v not in rule["allowed"]:
                problems.append(f"row {i}: {col} {v!r} is not an allowed value")
            elif "after" in rule and v < rule["after"]:
                problems.append(f"row {i}: {col} {v} is before {rule['after']}, a blank date turned into the epoch?")
    return problems

batch = [
    {"claim_id": 1, "amount": 120.0, "status": "paid", "submitted_at": "2026-03-15"},
    {"claim_id": 2, "amount": "80.00", "status": "paid", "submitted_at": "2026-03-15"},
    {"claim_id": 3, "amount": 45.0, "status": "Approved", "submitted_at": "1970-01-01"},
]
for p in check(batch, datetime(2026, 3, 14, 1, 0), datetime(2026, 3, 16, 6, 0)) or ["all good"]:
    print("CONTRACT", p)

LINEAGE = {  # output: inputs, as OpenLineage run events record them
    "dashboard.claims_paid": ["analytics.fct_claims"],
    "analytics.fct_claims": ["analytics.stg_claims", "analytics.dim_patient"],
    "analytics.stg_claims": ["raw.claims"],
    "analytics.dim_patient": ["raw.patients"],
}

def upstream(node, depth=0):
    print("  " * depth + node)
    for parent in LINEAGE.get(node, []):
        upstream(parent, depth + 1)

print("Where does the dashboard number come from?")
upstream("dashboard.claims_paid")
