# 1.1 What AI security and responsible AI are
# Example "score" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A first risk score: likelihood (1 to 5) times impact (1 to 5) for an AI help desk bot
risks = [
    ("prompt injection through emails", 4, 4),
    ("bot invents a refund rule", 3, 4),
    ("training data leaks in answers", 2, 5),
    ("cost runs away from spam requests", 3, 2),
]
for name, likely, impact in sorted(risks, key=lambda r: -r[1] * r[2]):
    score = likely * impact
    level = "HIGH" if score >= 15 else "MEDIUM" if score >= 8 else "LOW"
    print(f"{score:3d} {level:6s} {name}")
