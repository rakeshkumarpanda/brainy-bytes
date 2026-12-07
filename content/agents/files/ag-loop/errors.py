# 1.2 The agent loop and its harness
# Example "errors" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Tool errors go back to the model as data. The harness never crashes on them.
def flaky_search(query, _calls=[0]):
    _calls[0] += 1
    if _calls[0] == 1:
        raise TimeoutError("search took longer than 10 s")
    return "3 results for " + query

def run_tool(fn, args):
    try:
        return {"content": fn(**args), "is_error": False}
    except Exception as e:
        return {"content": type(e).__name__ + ": " + str(e), "is_error": True}

for attempt in range(1, 4):
    r = run_tool(flaky_search, {"query": "monsoon dates"})
    print("attempt", attempt, r)
    if not r["is_error"]:
        break
