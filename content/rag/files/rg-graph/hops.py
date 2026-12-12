# 2.3 Graph based retrieval
# Example "hops" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Multi hop question answering: walk the graph breadth first and keep the path as evidence
from collections import deque

edges = [
    ("XJ-4471", "has part", "Battery B7"), ("XJ-4471", "has part", "Screen S5"),
    ("Battery B7", "made by", "VoltCo"), ("Screen S5", "made by", "LumaTech"),
    ("VoltCo", "based in", "Pune"), ("XJ-4471", "ships with", "Charger C2"),
]

def path(start, goal):
    queue, seen = deque([(start, [start])]), {start}
    while queue:
        node, p = queue.popleft()
        if node == goal:
            return p
        for a, rel, b in edges:
            if a == node and b not in seen:
                seen.add(b)
                queue.append((b, p + [f"-{rel}->", b]))
    return None

print("Who makes the XJ-4471 battery?   ", " ".join(path("XJ-4471", "VoltCo")))
print("Where is the battery maker based?", " ".join(path("XJ-4471", "Pune")))
print("Path to a company with no link:  ", path("XJ-4471", "ACME Bank"))
