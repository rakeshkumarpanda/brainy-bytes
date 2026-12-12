# 2.1 Agent to agent with A2A
# Example "states" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# The A2A task life cycle as a small state machine. Final states cannot change again.
FINAL = {"COMPLETED", "FAILED", "CANCELED", "REJECTED"}
NEXT = {
    "SUBMITTED": {"WORKING", "REJECTED", "CANCELED"},
    "WORKING": {"INPUT_REQUIRED", "AUTH_REQUIRED", "COMPLETED", "FAILED", "CANCELED"},
    "INPUT_REQUIRED": {"WORKING", "CANCELED"},
    "AUTH_REQUIRED": {"WORKING", "CANCELED"},
}

def walk(events):
    state = "SUBMITTED"
    for e in events:
        if state in FINAL:
            return f"{state}: ignored {e}, the task is already over"
        if e not in NEXT[state]:
            return f"{state}: {e} is not allowed here"
        state = e
    return state

print(walk(["WORKING", "INPUT_REQUIRED", "WORKING", "COMPLETED"]))
print(walk(["WORKING", "COMPLETED", "WORKING"]))
print(walk(["COMPLETED"]))
