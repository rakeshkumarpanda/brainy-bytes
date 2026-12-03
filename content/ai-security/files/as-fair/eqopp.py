# 1.1 Fairness and bias: measuring and reducing unfair outcomes
# Example "eqopp" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Equal opportunity: among people who really are qualified, does each group get picked at the same rate?
people = [  # (group, really qualified, model picked)
    ("A", 1, 1), ("A", 1, 1), ("A", 1, 0), ("A", 0, 0), ("A", 0, 1),
    ("B", 1, 1), ("B", 1, 0), ("B", 1, 0), ("B", 0, 0), ("B", 0, 0),
]

def true_positive_rate(group):
    qualified = [p for p in people if p[0] == group and p[1] == 1]
    return sum(p[2] for p in qualified) / len(qualified)

a, b = true_positive_rate("A"), true_positive_rate("B")
print("TPR group A:", round(a, 2), " TPR group B:", round(b, 2))
print("equal opportunity gap:", round(a - b, 2))
