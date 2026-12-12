# 2.1 Zero trust models: the CISA maturity model, NIST builds and the DoD strategy
# Example "weakest" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A maturity snapshot: the overall picture is held back by the weakest pillar
STAGES = ["Traditional", "Initial", "Advanced", "Optimal"]
pillars = {"Identity": 2, "Devices": 1, "Networks": 1, "Applications and Workloads": 2, "Data": 0}

for name, level in pillars.items():
    bar = "#" * (level + 1) + "." * (3 - level)
    print(f"{name:27} {bar}  {STAGES[level]}")
weakest = min(pillars, key=pillars.get)
print("average stage:", round(sum(pillars.values()) / len(pillars), 1))
print("start next with:", weakest)
