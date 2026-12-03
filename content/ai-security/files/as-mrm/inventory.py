# 1.1 Model risk management: inventory, tiers and independent validation
# Example "inventory" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A model inventory check: every model has an owner, a tier and a validation that is not overdue
from datetime import date

TODAY = date(2026, 12, 3)
DUE_MONTHS = {1: 12, 2: 24, 3: 36}
models = [
    {"name": "credit-score", "owner": "risk", "tier": 1, "validated": date(2025, 10, 1)},
    {"name": "churn", "owner": "", "tier": 2, "validated": date(2025, 1, 15)},
    {"name": "support-bot", "owner": "cx", "tier": 1, "validated": None},
]
for m in models:
    issues = []
    if not m["owner"]:
        issues.append("no owner")
    if m["validated"] is None:
        issues.append("never validated")
    elif (TODAY - m["validated"]).days > DUE_MONTHS[m["tier"]] * 30:
        issues.append("validation overdue")
    print(m["name"], "OK" if not issues else issues)
