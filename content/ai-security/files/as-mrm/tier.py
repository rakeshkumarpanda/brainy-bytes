# 1.1 Model risk management: inventory, tiers and independent validation
# Example "tier" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Tier a model by how much harm a wrong answer could do. Higher tiers get deeper, more frequent validation.
def tier(impact, autonomy, opacity):
    score = {"low": 1, "medium": 2, "high": 3}[impact] * 2 + autonomy + opacity   # impact counts double
    return 1 if score >= 9 else 2 if score >= 6 else 3

print("credit decision model:", "tier", tier("high", 2, 2))
print("chat helper for staff:", "tier", tier("medium", 1, 3))
print("spam filter:", "tier", tier("low", 2, 1))
