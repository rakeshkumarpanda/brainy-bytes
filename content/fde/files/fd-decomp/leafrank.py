# 2.4 Problem decomposition
# Example "leafrank" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Which leaf first? Score impact (1-5), effort (1-5) and risk (1-5). High impact, low effort and low risk come first.
leaves = [
    ("Read forms", 5, 3, 2),
    ("Route inbox", 3, 1, 1),
    ("Policy lookup", 4, 2, 3),
    ("Fraud score", 5, 5, 5),
    ("Admin dashboard", 1, 2, 1),
]

def score(impact, effort, risk):
    return impact * (6 - effort) * (6 - risk)

for name, i, e, r in sorted(leaves, key=lambda x: score(*x[1:]), reverse=True):
    print(f"{name:16s} impact {i} effort {e} risk {r}  score {score(i, e, r):3d}")
