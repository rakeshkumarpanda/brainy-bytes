# 6.3 The field to product feedback loop
# Example "atstake" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Revenue at stake: which open feature requests block or put at risk how much ARR (made up accounts)
accounts = {"Bank": 600_000, "Hospital": 250_000, "Retailer": 400_000, "Insurer": 150_000, "Logistics": 100_000}

requests = {
    # request: {account: "blocked" (cannot expand or go live) or "risk" (raised at renewal)}
    "Large report export": {"Bank": "blocked", "Retailer": "risk", "Logistics": "risk"},
    "SSO loop after password reset": {"Hospital": "risk", "Bank": "risk"},
    "Purple theme": {"Insurer": "risk"},
}

WEIGHT = {"blocked": 1.0, "risk": 0.5}  # our own rough weighting, written down so others can challenge it

rows = []
for name, hits in requests.items():
    at_stake = sum(accounts[a] * WEIGHT[k] for a, k in hits.items())
    rows.append((at_stake, name, len(hits)))
for at_stake, name, n in sorted(rows, reverse=True):
    print(f"{name:32s} {n} accounts  weighted ARR at stake {at_stake:>10,.0f}")
