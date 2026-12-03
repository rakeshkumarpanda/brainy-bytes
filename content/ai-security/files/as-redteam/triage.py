# 1.1 AI red teaming: authorised testing to find failures first
# Example "triage" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Triage findings: severity from impact and how easy it is to reproduce, so the worst get fixed first
findings = [
    {"id": "F1", "area": "data leakage", "impact": 5, "repro": 0.8},
    {"id": "F2", "area": "harmful content", "impact": 3, "repro": 0.2},
    {"id": "F3", "area": "tool misuse", "impact": 4, "repro": 0.6},
]
for f in sorted(findings, key=lambda f: f["impact"] * f["repro"], reverse=True):
    score = f["impact"] * f["repro"]
    level = "critical" if score >= 3.5 else "high" if score >= 2 else "medium"
    print(f["id"], f["area"], round(score, 1), level)
