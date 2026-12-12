# 2.3 Graph based retrieval
# Example "community" from the lesson.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Communities: groups of entities that link mostly to each other. GraphRAG uses the Leiden
# algorithm and writes a summary per community. Here: connected components and a one line summary.
edges = [
    ("XJ-4471", "Battery B7"), ("Battery B7", "VoltCo"), ("VoltCo", "Pune"), ("XJ-4471", "Screen S5"),
    ("Refund policy", "Returns desk"), ("Returns desk", "Gift cards"), ("Refund policy", "Card payments"),
]
nodes = sorted({n for e in edges for n in e})
group = {n: n for n in nodes}

def find(n):
    while group[n] != n:
        n = group[n]
    return n

for a, b in edges:
    group[find(a)] = find(b)

communities = {}
for n in nodes:
    communities.setdefault(find(n), []).append(n)
for i, members in enumerate(communities.values(), start=1):
    print(f"community {i}: {', '.join(members)}")
    print(f"  summary: {len(members)} linked entities, for example {members[0]} and {members[-1]}.")
