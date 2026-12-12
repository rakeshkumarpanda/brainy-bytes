# 1.2 Building MCP servers in Python and TypeScript
# Example "deco" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# How an SDK turns a typed function into a tool definition: read the name, docstring and type hints.
import inspect

JSON_TYPE = {str: "string", int: "integer", float: "number", bool: "boolean"}
REGISTRY = {}

def tool(fn):
    sig = inspect.signature(fn)
    props, required = {}, []
    for name, p in sig.parameters.items():
        props[name] = {"type": JSON_TYPE[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    REGISTRY[fn.__name__] = {"description": inspect.getdoc(fn),
                             "inputSchema": {"type": "object", "properties": props, "required": required}}
    return fn

@tool
def renew(title: str, days: int = 7) -> str:
    """Renew a borrowed library book for some more days."""
    return title + " renewed for " + str(days) + " days"

print(REGISTRY["renew"]["description"])
print(REGISTRY["renew"]["inputSchema"])
