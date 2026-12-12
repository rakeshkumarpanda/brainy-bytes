# 2.4 Careers and next steps
# Example "portfolio" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Portfolio check: does each project show what employers look for?
WANT = ["working agent", "tools or MCP", "eval suite", "traces", "security notes", "write up"]

projects = {
    "train ticket agent": ["working agent", "tools or MCP", "eval suite", "write up"],
    "research team": ["working agent", "tools or MCP", "traces"],
}
for name, has in projects.items():
    missing = [w for w in WANT if w not in has]
    print(f"{name}: {len(has)}/{len(WANT)} -> add {missing}")
