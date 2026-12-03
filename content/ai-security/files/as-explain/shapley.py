# 1.2 Explainability: showing why a model decided
# Example "shapley" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Exact Shapley values for a tiny model with 3 features: average each feature's added value over every order
from itertools import permutations

baseline = {"income": 50, "debt": 30, "years": 5}
person = {"income": 45, "debt": 50, "years": 3}

def score(x):
    return 50 + 0.5 * (x["income"] - 50) - 0.6 * (x["debt"] - 30) + 1.5 * (x["years"] - 5)

names = list(person)
shap = {n: 0.0 for n in names}
orders = list(permutations(names))
for order in orders:
    x = dict(baseline)
    for n in order:
        before = score(x)
        x[n] = person[n]
        shap[n] += (score(x) - before) / len(orders)

print("average applicant score:", score(baseline))
for n in names:
    print(n, round(shap[n], 2))
print("this applicant:", score(person))
