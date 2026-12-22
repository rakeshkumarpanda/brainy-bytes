# 1.4 Stakeholders, champions and hard conversations
# Example "escalate" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# The escalation ladder: days blocked times an impact weight decides how far up the news must go
RUNGS = [("peer who owns the task", 0), ("their manager", 6), ("the sponsor", 14), ("your own leadership", 28)]
WEIGHT = {"low": 1, "medium": 2, "high": 4}

def climb(days, impact):
    score = days * WEIGHT[impact]
    told = [name for name, need in RUNGS if score >= need]
    return score, told

for blocker, days, impact in [("Firewall change for the model API", 4, "medium"),
                              ("Data access for the eval set", 9, "medium"),
                              ("Production database credentials", 8, "high")]:
    score, told = climb(days, impact)
    print(f"{blocker}: {days} days x {WEIGHT[impact]} = {score}. Tell: {', '.join(told)}")
