# 3.1 Rapid prototyping on customer data
# Example "synthrows" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Synthetic rows that look like the customer's data, with no real person in them.
# Match the shape (columns, types, ranges, blanks) you saw in a sample, not the values.
import random

random.seed(7)
TEAMS = ["motor", "home", "travel"]

def fake_claim(i):
    opened = random.randint(1, 90)
    row = {"id": 1000 + i, "team": random.choice(TEAMS), "days_open": opened,
           "amount": round(random.uniform(200, 9000), 2)}
    if random.random() < 0.2:
        row["amount"] = None   # the real sample had blanks, so the fake data has them too
    return row

rows = [fake_claim(i) for i in range(6)]
for r in rows:
    print(r)
blank = sum(1 for r in rows if r["amount"] is None)
print(f"{blank} of {len(rows)} rows have a blank amount, so the prototype must handle it")
