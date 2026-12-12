stages = ["Traditional", "Initial", "Advanced", "Optimal"]
answers = {"Identity": "Advanced", "Devices": "Initial", "Networks": "Traditional", "Applications and Workloads": "Initial", "Data": "Traditional"}
scores = {p: stages.index(s) for p, s in answers.items()}
total = sum(scores.values())
print("total points:", total, "of", 3 * len(scores))
print("percent:", round(100 * total / (3 * len(scores))))
low = [p for p, v in scores.items() if v == min(scores.values())]
print("lowest:", ", ".join(low))
