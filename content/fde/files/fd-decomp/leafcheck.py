# 2.4 Problem decomposition
# Example "leafcheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# A decomposition as data: every leaf needs an input and an owner, and the build order comes from the dependencies
tree = {
    "Pay claims faster": ["Intake", "Checks", "Approval"],
    "Intake": ["Read forms", "Route inbox"],
    "Checks": ["Policy lookup"],
    "Approval": ["Review screen"],
}
leaves = {
    # leaf: (input data, owner at the customer, needs these leaves first)
    "Read forms": ("scanned PDF forms", "Claims IT", []),
    "Route inbox": ("shared inbox", "", []),
    "Policy lookup": ("policy API", "Platform team", []),
    "Review screen": ("form fields and policy status", "Claims team lead", ["Read forms", "Policy lookup"]),
}

def walk(node, depth=0):
    print("  " * depth + node)
    for child in tree.get(node, []):
        walk(child, depth + 1)

walk("Pay claims faster")
for leaf, (data, owner, _) in leaves.items():
    if not data or not owner:
        print(f"GAP: {leaf} has no {'owner' if not owner else 'input'}")

order, done = [], set()
while len(order) < len(leaves):
    ready = sorted(l for l, v in leaves.items() if l not in done and all(d in done for d in v[2]))
    if not ready:
        raise SystemExit("a loop in the dependencies")
    order += ready
    done.update(ready)
print("Build order:", " -> ".join(order))
