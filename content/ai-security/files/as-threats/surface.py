# 1.2 The AI threat landscape: attacks across the life of a model
# Example "surface" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Count the attack surface of a small AI app: every input path is a door to guard
paths = {
    "user chat box": "prompt",
    "uploaded PDF": "document",
    "web search results": "document",
    "nightly training data": "data",
    "model downloaded from a hub": "artifact",
    "Python packages": "artifact",
}
by_kind = {}
for path, kind in paths.items():
    by_kind.setdefault(kind, []).append(path)
for kind, items in by_kind.items():
    print(f"{kind:9s} {len(items)}: {items}")
print("total doors to guard:", len(paths))
