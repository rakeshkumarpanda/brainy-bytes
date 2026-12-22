# 6.3 The field to product feedback loop
# Example "cluster" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Cluster field issues from several customers by shared words, score reach x pain, and write a field report
STOP = set("a an the to of in on for and or is are it at by with from when not no can".split())

issues = [  # customer, pain 1 to 5, what happened
    ("Bank", 4, "export to csv fails on large reports"),
    ("Hospital", 3, "sso login loops after password change"),
    ("Retailer", 5, "export to csv times out for big reports"),
    ("Insurer", 2, "wants a purple theme"),
    ("Bank", 3, "sso login loop after reset"),
    ("Logistics", 4, "csv export fails on reports over 10k rows"),
]

def words(text):
    return {w for w in text.lower().split() if w not in STOP}

def jaccard(a, b):
    return len(a & b) / len(a | b)

groups = []
for cust, pain, text in issues:
    w = words(text)
    best = max(groups, key=lambda g: jaccard(w, g["words"]), default=None)
    if best and jaccard(w, best["words"]) >= 0.25:
        best["items"].append((cust, pain, text))
        best["words"] |= w
    else:
        groups.append({"words": set(w), "items": [(cust, pain, text)]})

for g in groups:
    custs = {c for c, _, _ in g["items"]}
    g["reach"] = len(custs)
    g["pain"] = sum(p for _, p, _ in g["items"]) / len(g["items"])
    g["score"] = round(g["reach"] * g["pain"], 1)
groups.sort(key=lambda g: g["score"], reverse=True)

top = groups[0]
print(f"## Field note: {top['items'][0][2]}")
print(f"Reach: {top['reach']} customers. Average pain {top['pain']:.1f} of 5. Score {top['score']}.")
for cust, pain, text in top["items"]:
    print(f"- {cust} (pain {pain}): {text}")
print("Other groups:", ", ".join(f"{g['items'][0][2]} ({g['score']})" for g in groups[1:]))
