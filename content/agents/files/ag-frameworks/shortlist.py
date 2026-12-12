# 2.2 Choosing an agent framework
# Example "shortlist" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Shortlist frameworks: keep those in your language, then sort by the need that matters most.
FRAMEWORKS = [
    {"name": "Plain SDK loop", "langs": {"python", "typescript", "csharp"}, "control": 3, "speed": 1, "teams": 1},
    {"name": "LangGraph", "langs": {"python", "typescript"}, "control": 3, "speed": 1, "teams": 2},
    {"name": "OpenAI Agents SDK", "langs": {"python", "typescript"}, "control": 2, "speed": 3, "teams": 3},
    {"name": "Microsoft Agent Framework", "langs": {"python", "csharp"}, "control": 2, "speed": 2, "teams": 3},
    {"name": "CrewAI", "langs": {"python"}, "control": 1, "speed": 3, "teams": 3},
    {"name": "Mastra", "langs": {"typescript"}, "control": 2, "speed": 3, "teams": 2},
]

def shortlist(lang, need):
    ok = [f for f in FRAMEWORKS if lang in f["langs"]]
    return [(f["name"], f[need]) for f in sorted(ok, key=lambda f: -f[need])]

print(shortlist("python", "control"))
print(shortlist("typescript", "speed"))
