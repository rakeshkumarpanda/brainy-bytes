# 1.2 Building MCP servers in Python and TypeScript
# Example "check" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Check arguments against the schema before running the tool. Bad input becomes a tool error the model can read.
SCHEMA = {"properties": {"title": {"type": "string"}, "days": {"type": "integer"}}, "required": ["title"]}
PY = {"string": str, "integer": int}

def validate(args):
    problems = []
    for name in SCHEMA["required"]:
        if name not in args:
            problems.append(name + " is required")
    for name, value in args.items():
        if name not in SCHEMA["properties"]:
            problems.append(name + " is not a known argument")
        elif type(value) is not PY[SCHEMA["properties"][name]["type"]]:
            problems.append(name + " should be " + SCHEMA["properties"][name]["type"])
    return problems

for args in [{"title": "Malgudi Days", "days": 7}, {"days": "seven"}, {"title": "Gitanjali", "colour": "red"}]:
    bad = validate(args)
    print({"isError": True, "text": "; ".join(bad)} if bad else {"isError": False, "text": "renewed"})
