# 4.5 Getting safe access to customer data
# Example "synth" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Synthetic claims that keep the shape of the real table: same columns, types, null rate and joins, no real people
import random

rng = random.Random(42)              # a fixed seed, so the whole team gets the same fake data
REGIONS = ["north", "south", "east"]
STATUS = [("paid", 0.70), ("pending", 0.20), ("rejected", 0.10)]

def pick(weighted):
    r, total = rng.random(), 0.0
    for value, w in weighted:
        total += w
        if r < total:
            return value
    return weighted[-1][0]

patients = [{"id": i, "region": rng.choice(REGIONS), "age": rng.randint(18, 90)} for i in range(1, 201)]
claims = []
for c in range(1, 1001):
    p = rng.choice(patients)                       # every claim points at a real synthetic patient
    amount = round(rng.lognormvariate(5, 0.8), 2)  # many small claims, a few large ones, like real money
    note = None if rng.random() < 0.15 else "ok"   # keep the 15 percent null rate the profile showed
    claims.append({"id": c, "patient_id": p["id"], "amount": amount, "status": pick(STATUS), "note": note})

ids = {p["id"] for p in patients}
print("patients", len(patients), "claims", len(claims))
print("every claim joins:", all(c["patient_id"] in ids for c in claims))
print("null notes:", sum(c["note"] is None for c in claims), "of", len(claims))
for s, _ in STATUS:
    print(f"{s:9s}", sum(c["status"] == s for c in claims))
amounts = sorted(c["amount"] for c in claims)
print("median amount", amounts[len(amounts) // 2], "largest", amounts[-1])
