# 1.1 One agent or many
# Example "split" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Can this task be split? Group parts that depend on each other. Each group can go to its own helper.
def groups(parts, deps):
    owner = {p: p for p in parts}
    def find(p):
        while owner[p] != p:
            p = owner[p]
        return p
    for a, b in deps:                       # a depends on b: they must stay together
        owner[find(a)] = find(b)
    out = {}
    for p in parts:
        out.setdefault(find(p), []).append(p)
    return list(out.values())

research = ["prices", "safety", "battery", "reviews"]
print("research:", groups(research, []))

coding = ["api.py", "models.py", "tests.py", "docs.md"]
print("coding:  ", groups(coding, [("api.py", "models.py"), ("tests.py", "api.py")]))
