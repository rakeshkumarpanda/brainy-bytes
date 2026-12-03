# 2.1 Responsible AI principles: from values to checks
# Example "compare" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The same ideas appear in every framework, under different names
frameworks = {
    "OECD 2019/2024": {"fairness", "transparency", "robustness", "accountability", "human rights"},
    "EU HLEG 2019": {"human oversight", "robustness", "privacy", "transparency", "fairness", "wellbeing", "accountability"},
    "NIST AI RMF 2023": {"reliability", "safety", "robustness", "accountability", "transparency", "privacy", "fairness"},
}
common = set.intersection(*frameworks.values())
print("in all three:", sorted(common))
for name, ideas in frameworks.items():
    print(f"{name:17s} only here: {sorted(ideas - common)}")
