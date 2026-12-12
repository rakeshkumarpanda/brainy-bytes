# 2.4 Careers and next steps
# Example "gaps" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Skill gap check: rate yourself 0 to 3 on each skill, and list what to learn next for your target role.
ROLES = {
    "agent engineer": ["python_or_ts", "model_apis", "tools_and_mcp", "agent_design", "evals", "tracing"],
    "eval engineer": ["python_or_ts", "statistics", "evals", "graders", "benchmarks", "tracing"],
    "security engineer": ["security_basics", "tools_and_mcp", "prompt_injection", "sandboxing", "evals"],
}
me = {"python_or_ts": 3, "model_apis": 2, "tools_and_mcp": 1, "agent_design": 1, "evals": 0, "statistics": 2}

def next_steps(role):
    need = ROLES[role]
    gaps = sorted(need, key=lambda s: me.get(s, 0))
    return [s for s in gaps if me.get(s, 0) < 2]

for role in ROLES:
    print(role.ljust(18), "learn next:", next_steps(role))
