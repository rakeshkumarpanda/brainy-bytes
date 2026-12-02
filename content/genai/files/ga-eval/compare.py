# 1.1 Evaluating LLM applications
# Example "compare" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Compare two prompt versions on the same test set and list regressions
v1 = {"refund": 9, "address": 8, "late": 6, "discount": 7, "rude": 4, "hindi": 5, "privacy": 3, "size": 8}
v2 = {"refund": 8, "address": 8, "late": 8, "discount": 5, "rude": 8, "hindi": 7, "privacy": 9, "size": 7}
bar = 7
p1 = sum(s >= bar for s in v1.values())
p2 = sum(s >= bar for s in v2.values())
print(f"v1 passes {p1}/8, v2 passes {p2}/8")
for case in v1:
    if (v1[case] >= bar) and not (v2[case] >= bar):
        print("regression:", case, v1[case], "->", v2[case])
    if not (v1[case] >= bar) and (v2[case] >= bar):
        print("fixed:     ", case, v1[case], "->", v2[case])
