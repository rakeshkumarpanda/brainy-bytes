# 3.2 Careers in edge AI, and revision
# Example "match" from the lesson.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).

# Which edge AI role fits you best? Compare your skills with each role's needs (scores 0 to 5)
roles = {
    "On-device ML engineer": {"ml": 4, "systems": 4, "hardware": 3, "mobile": 3},
    "Embedded ML engineer": {"ml": 3, "systems": 4, "hardware": 5, "mobile": 1},
    "ML compiler or kernel engineer": {"ml": 3, "systems": 5, "hardware": 5, "mobile": 1},
    "Mobile ML developer": {"ml": 3, "systems": 3, "hardware": 2, "mobile": 5},
    "Edge MLOps engineer": {"ml": 3, "systems": 5, "hardware": 2, "mobile": 2},
}
me = {"ml": 4, "systems": 3, "hardware": 2, "mobile": 4}

for role, need in roles.items():
    gap = sum(max(0, need[s] - me[s]) for s in need)
    print(role.ljust(32), "gap", gap)
