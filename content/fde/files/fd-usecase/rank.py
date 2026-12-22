# 2.3 Choosing the use case and the business case
# Example "rank" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Rank candidate use cases: drop those whose data is not ready, then sort by value times feasibility
cases = [
    # (name, value 0-10, feasibility now 0-10, data readiness 0-10)
    ("Read claim forms", 8, 7, 7),
    ("Sales email writer", 4, 9, 8),
    ("Fraud spotting", 9, 4, 3),
    ("Policy question bot", 6, 6, 5),
    ("Broker portal summary", 5, 5, 2),
]
GATE = 5  # lowest data readiness we accept for a first use case

ready = [c for c in cases if c[3] >= GATE]
parked = [c for c in cases if c[3] < GATE]
ready.sort(key=lambda c: c[1] * c[2], reverse=True)
for name, value, feasible, data in ready:
    print(f"{name:22s} score {value * feasible:3d}   data {data}")
for name, value, feasible, data in parked:
    print(f"{name:22s} parked: data {data} is under the gate of {GATE}")
print("First use case:", ready[0][0])
