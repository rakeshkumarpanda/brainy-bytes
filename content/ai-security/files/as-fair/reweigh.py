# 1.1 Fairness and bias: measuring and reducing unfair outcomes
# Example "reweigh" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Reweighing (Kamiran and Calders 2012): give each (group, label) cell the weight that makes group and label independent
counts = {("A", 1): 40, ("A", 0): 20, ("B", 1): 10, ("B", 0): 30}
total = sum(counts.values())
group = {g: sum(v for (gg, _), v in counts.items() if gg == g) for g in "AB"}
label = {y: sum(v for (_, yy), v in counts.items() if yy == y) for y in (0, 1)}

for (g, y), n in counts.items():
    expected = group[g] * label[y] / total
    print(g, y, "weight:", round(expected / n, 2))
