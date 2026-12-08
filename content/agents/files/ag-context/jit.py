# 1.1 Context engineering for agents
# Example "jit" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Just in time retrieval: keep small references in context, load the details only when a step needs them.
FILES = {
    "orders/2026-11.csv": "order_id,amount\n" + "4001,250\n" * 500,      # a big file: 500 rows
    "docs/refunds.md": "Refunds are allowed within 30 days if the item is unused.",
}

context = ["You can read files with head(path, n). Files: " + ", ".join(FILES)]

def head(path, n):
    lines = FILES[path].splitlines()[:n]
    return "\n".join(lines)

context.append(head("docs/refunds.md", 1))          # small and needed now
context.append(head("orders/2026-11.csv", 3))        # only a peek at a big file
print("\n---\n".join(context))
print("characters in context:", sum(len(c) for c in context), "of", sum(len(t) for t in FILES.values()), "available")
