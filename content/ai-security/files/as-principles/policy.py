# 2.1 Responsible AI principles: from values to checks
# Example "policy" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Turn principles into rules a team can check before launch
rules = [
    ("fairness", "approval gap between any two groups is below 5 points", lambda m: m["gap"] < 5),
    ("transparency", "users are told they are talking to AI", lambda m: m["disclosed"]),
    ("human oversight", "a person reviews every rejection on request", lambda m: m["appeal"]),
    ("privacy", "no personal data kept longer than 90 days", lambda m: m["keep_days"] <= 90),
]
model = {"gap": 7.5, "disclosed": True, "appeal": True, "keep_days": 365}
for name, text, test in rules:
    print(("PASS " if test(model) else "FAIL ") + f"{name:15s} {text}")
