# 7.8 Security and privacy architecture
# Example "threats" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# From a drawing to a list of questions: every part, every kind of threat that fits it, the most exposed parts first.
KIND = {"person": "SR", "process": "STRIDE", "store": "TRID", "flow": "TID"}
NAME = {"S": "spoofing", "T": "tampering", "R": "repudiation", "I": "disclosure", "D": "denial", "E": "privilege"}

parts = [("customer", "person", 0, 2), ("customer to app", "flow", 1, 3), ("app", "process", 1, 3),
         ("app to database", "flow", 0, 3), ("database", "store", 0, 3), ("test copy of the data", "store", 1, 3)]
# name, kind, does it touch the outside world (0 or 1), how bad is a loss (1 to 3)

rows = []
for name, kind, outside, harm in parts:
    rows.append((harm * (1 + outside), name, KIND[kind]))
rows.sort(reverse=True)
print("questions in all:", sum([len(r[2]) for r in rows]))
for weight, name, letters in rows:
    print(f"{weight}  {name}: " + ", ".join([NAME[x] for x in letters]))
