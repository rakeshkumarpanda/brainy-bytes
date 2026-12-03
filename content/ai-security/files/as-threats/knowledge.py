# 1.2 The AI threat landscape: attacks across the life of a model
# Example "knowledge" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What an attacker knows changes what they can try, and what you must protect
levels = {
    "white box": {"weights": True, "training data": True, "can query": True},
    "gray box": {"weights": False, "training data": True, "can query": True},
    "black box": {"weights": False, "training data": False, "can query": True},
}
for name, k in levels.items():
    known = [x for x, v in k.items() if v]
    print(f"{name:9s} knows: {', '.join(known)}")
print("Defence idea: keep weights and data private, and limit and watch queries.")
