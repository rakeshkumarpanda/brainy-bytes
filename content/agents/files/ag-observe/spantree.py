# 2.1 Observability and tracing
# Example "spantree" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A trace is a tree of spans. Each span has a name, a parent, a start, a duration and attributes.
spans = [
    {"id": 1, "parent": None, "name": "invoke_agent Travel agent", "start": 0.0, "dur": 6.2},
    {"id": 2, "parent": 1, "name": "chat claude-model", "start": 0.0, "dur": 1.2, "in": 1800, "out": 120},
    {"id": 3, "parent": 1, "name": "execute_tool search_trains", "start": 1.2, "dur": 2.0},
    {"id": 4, "parent": 1, "name": "chat claude-model", "start": 3.2, "dur": 0.9, "in": 3100, "out": 80},
    {"id": 5, "parent": 1, "name": "execute_tool book_ticket", "start": 4.1, "dur": 0.8, "error": "timeout"},
    {"id": 6, "parent": 1, "name": "chat claude-model", "start": 4.9, "dur": 1.3, "in": 3400, "out": 150},
]

def show(parent, depth):
    for s in spans:
        if s["parent"] == parent:
            flag = "  <- " + s["error"] if "error" in s else ""
            print("  " * depth + f"{s['name']} ({s['dur']} s){flag}")
            show(s["id"], depth + 1)

show(None, 0)
print("input tokens:", sum(s.get("in", 0) for s in spans), "| errors:", sum("error" in s for s in spans))
