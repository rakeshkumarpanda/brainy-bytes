# 4.7 Data pipelines for FDEs
# Example "scd2" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A star schema with a slowly changing dimension, type 2: a new row per change, so old facts keep old values
dim = [  # surrogate key, natural key, city, valid from, valid to (None means current)
    {"sk": 1, "customer": "C1", "city": "York", "valid_from": "2026-01-01", "valid_to": None},
    {"sk": 2, "customer": "C2", "city": "Bath", "valid_from": "2026-01-01", "valid_to": None},
]

def scd2(customer, city, day):
    cur = next(r for r in dim if r["customer"] == customer and r["valid_to"] is None)
    if cur["city"] == city:
        return "no change"
    cur["valid_to"] = day                                    # close the old version
    dim.append({"sk": len(dim) + 1, "customer": customer, "city": city, "valid_from": day, "valid_to": None})
    return f"new version sk={len(dim)}"

print(scd2("C1", "Leeds", "2026-03-01"))
print(scd2("C2", "Bath", "2026-03-01"))
for r in dim:
    print(r)

def key_at(customer, day):                                   # the version that was true on that day
    for r in dim:
        if r["customer"] == customer and r["valid_from"] <= day and (r["valid_to"] is None or day < r["valid_to"]):
            return r["sk"]

orders = [("O1", "C1", "2026-01-20", 100), ("O2", "C1", "2026-03-05", 50), ("O3", "C2", "2026-02-10", 70)]
fact = [{"order": o, "customer_sk": key_at(c, d), "day": d, "amount": a} for o, c, d, a in orders]
city = {r["sk"]: r["city"] for r in dim}
totals = {}
for f in fact:
    totals[city[f["customer_sk"]]] = totals.get(city[f["customer_sk"]], 0) + f["amount"]
print("fact rows:", [(f["order"], f["customer_sk"]) for f in fact])
print("sales by city, as it was at the time:", totals)
