# 1.2 Explainability: showing why a model decided
# Example "counter" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A counterfactual explanation: the smallest change that would flip the decision
def score(income, debt):
    return 50 + 0.5 * (income - 50) - 0.6 * (debt - 30)

income, debt = 45, 50
print("score now:", score(income, debt), "decision:", "approve" if score(income, debt) >= 50 else "decline")
d = debt
while score(income, d) < 50 and d > 0:
    d -= 1
print("If your debt were", d, "instead of", debt, "you would be approved.")
