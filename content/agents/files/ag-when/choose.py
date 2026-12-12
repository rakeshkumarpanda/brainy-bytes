# 1.3 Workflow or agent: choosing the simplest design
# Example "choose" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# The four questions as code. Each answer moves you up only when you must.
def choose(steps, steps_known, mistake_costly):
    if steps == 1:
        return "single model call"
    if steps_known == "yes":
        return "workflow"
    if steps_known == "mostly":
        return "workflow with routing"
    if mistake_costly:
        return "agent with human approval"
    return "autonomous agent inside limits"

cases = [
    ("Translate one email", 1, "yes", False),
    ("Read invoice, check totals, file it", 3, "yes", True),
    ("Answer support tickets of 4 kinds", 3, "mostly", True),
    ("Fix any failing test in a code base", 12, "no", True),
    ("Collect news links on a topic overnight", 15, "no", False),
]
for name, n, known, costly in cases:
    print(f"{name:42} -> {choose(n, known, costly)}")
