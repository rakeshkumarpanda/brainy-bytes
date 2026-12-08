# 1.1 Context engineering for agents
# Example "clear" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Tool result clearing: once the context passes a trigger, replace old tool results with a short placeholder.
history = [("user", "Find why the build fails", 40)]
for i in range(1, 9):
    history.append(("tool_use", "read_file part " + str(i), 30))
    history.append(("tool_result", "file text part " + str(i), 6000))

def tokens(h):
    return sum(size for _, _, size in h)

def clear_old(h, trigger, keep):
    if tokens(h) <= trigger:
        return h
    results = [i for i, (kind, _, _) in enumerate(h) if kind == "tool_result"]
    for i in results[:-keep]:
        h[i] = ("tool_result", "[cleared to save space]", 8)
    return h

print("before:", tokens(history), "tokens")
history = clear_old(history, trigger=30000, keep=3)
print("after: ", tokens(history), "tokens")
print([text for kind, text, _ in history if kind == "tool_result"])
