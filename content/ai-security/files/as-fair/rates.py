# 1.1 Fairness and bias: measuring and reducing unfair outcomes
# Example "rates" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Selection rate for each group, and the impact ratio used by the four fifths rule
picked = {"group A": (30, 100), "group B": (18, 100)}     # (selected, applicants)

rates = {g: s / n for g, (s, n) in picked.items()}
for g, r in rates.items():
    print(g, "selection rate:", r)
ratio = min(rates.values()) / max(rates.values())
print("impact ratio:", round(ratio, 2))
print("passes the four fifths rule:", ratio >= 0.8)
