# 3.1 Rapid prototyping on customer data
# Example "keeptoss" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Throwaway or evolutionary? Score five answers about the prototype before writing code
USERS = {"demo": 0, "pilot": 1, "dept": 2}
DATA = {"synth": 0, "sample": 1, "live": 2}
OWNER = {"none": 0, "us": 1, "cust": 2}
SENS = {"none": 0, "internal": 1, "reg": 2}

def keep_or_toss(users, data, weeks, owner, sens):
    score = USERS[users] + DATA[data] + OWNER[owner] + SENS[sens]
    score += 2 if weeks > 12 else 1 if weeks > 4 else 0
    return ("evolve" if score >= 5 else "throwaway"), score

cases = [
    ("Steering group demo", "demo", "synth", 2, "none", "none"),
    ("Pilot for one claims team", "pilot", "sample", 10, "us", "internal"),
    ("Department tool on patient data", "dept", "live", 52, "cust", "reg"),
]
for name, *answers in cases:
    kind, score = keep_or_toss(*answers)
    print(f"{name:32s} score {score:2d} -> {kind}")
