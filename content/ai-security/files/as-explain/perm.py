# 1.2 Explainability: showing why a model decided
# Example "perm" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Permutation importance: shuffle one column and see how much accuracy drops
import random
random.seed(1)

rows = [(income, debt) for income in range(20, 100, 20) for debt in range(0, 80, 20)]
truth = [1 if inc - debt > 20 else 0 for inc, debt in rows]

def model(inc, debt):
    return 1 if inc - debt > 20 else 0

def accuracy(data):
    return sum(model(*r) == t for r, t in zip(data, truth)) / len(truth)

base = accuracy(rows)
for col, name in [(0, "income"), (1, "debt")]:
    values = [r[col] for r in rows]
    random.shuffle(values)
    shuffled = [(v, r[1]) if col == 0 else (r[0], v) for r, v in zip(rows, values)]
    print(name, "importance:", round(base - accuracy(shuffled), 2))
