# 3.2 The zero trust roadmap: protect surfaces, waves, metrics and people
# Example "backlog" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Rank a zero trust backlog by risk removed per week of effort
backlog = [
    ("Phishing resistant MFA for admins", 30, 3),
    ("Remove remote access without MFA", 25, 2),
    ("Device compliance in sign in policy", 15, 6),
    ("Micro-segment the data centre", 15, 20),
    ("Label sensitive files", 10, 10),
]
ranked = sorted(backlog, key=lambda item: item[1] / item[2], reverse=True)
week = 0
for name, risk, weeks in ranked:
    week += weeks
    print(f"{risk / weeks:5.1f} per week  done by week {week:2}  {name}")
