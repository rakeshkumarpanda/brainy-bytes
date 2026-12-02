# 2.3 Advanced RAG: corrective, agentic and graph RAG
# Example "graph" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny knowledge graph: facts as (subject, relation, object), searched by following links
from collections import deque
edges = [("Asha", "works_at", "Acme"), ("Acme", "based_in", "Pune"), ("Ravi", "manages", "Asha"),
         ("Acme", "makes", "solar panels"), ("Pune", "in_state", "Maharashtra")]
graph = {}
for s, r, o in edges:
    graph.setdefault(s, []).append((r, o))

def path(start, goal):
    q, seen = deque([(start, [])]), {start}
    while q:
        node, trail = q.popleft()
        if node == goal:
            return trail
        for r, o in graph.get(node, []):
            if o not in seen:
                seen.add(o)
                q.append((o, trail + [f"{node} {r} {o}"]))
    return None

print("How is Asha linked to Maharashtra?")
for fact in path("Asha", "Maharashtra"):
    print("  ", fact)
