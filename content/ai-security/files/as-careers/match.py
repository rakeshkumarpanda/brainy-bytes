# 2.3 Careers in AI security and responsible AI, and revision
# Example "match" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Which role fits you best? Compare your skills with each role's needs (scores 0 to 5)
roles = {
    "AI security engineer": {"security": 5, "ml": 4, "governance": 2, "communication": 3},
    "AI red teamer": {"security": 5, "ml": 3, "governance": 1, "communication": 4},
    "AI governance and risk analyst": {"security": 2, "ml": 2, "governance": 5, "communication": 5},
    "Responsible AI scientist": {"security": 1, "ml": 5, "governance": 3, "communication": 4},
}
me = {"security": 4, "ml": 2, "governance": 4, "communication": 4}

for role, need in roles.items():
    gap = sum(max(0, need[s] - me[s]) for s in need)
    print(role.ljust(32), "gap", gap)
