# 2.2 Threat modelling AI systems: STRIDE, trust boundaries and ATLAS
# Example "rank" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Rank threats with likelihood x impact and say who owns each fix
threats = [
    ("indirect prompt injection from web pages", 4, 4, "app team"),
    ("vector DB returns another tenant's files", 2, 5, "platform team"),
    ("model API key leaked in logs", 2, 4, "security team"),
    ("token flood runs up cost", 3, 3, "platform team"),
]
for name, l, i, owner in sorted(threats, key=lambda t: -t[1] * t[2]):
    print(f"{l * i:3d}  {name:42s} owner: {owner}")
