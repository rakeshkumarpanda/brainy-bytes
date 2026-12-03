# 1.2 The AI threat landscape: attacks across the life of a model
# Example "lifecycle" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Where can each kind of attack happen in the life of a model?
stages = ["collect data", "train", "package and share", "deploy", "answer users"]
families = {
    "poisoning": ["collect data", "train"],
    "supply chain": ["package and share", "deploy"],
    "evasion": ["answer users"],
    "privacy": ["answer users"],
    "misuse of generative AI": ["answer users"],
}
for st in stages:
    hits = [f for f, where in families.items() if st in where]
    print(f"{st:18s} -> {', '.join(hits) if hits else 'normal IT security'}")
