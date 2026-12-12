# 1.1 Designing tools that models use well
# Example "schema" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Turn a typed Python function into a tool definition automatically, the way SDK helpers do
import inspect, json

TYPES = {str: "string", int: "integer", float: "number", bool: "boolean"}

def train_status(train_number: str, date: str = "today") -> str:
    """Live running status and delay of an Indian Railways train.
    Use it when the user asks if a train is late or where it is now.
    train_number is the 5 digit number, such as 12127. date is YYYY-MM-DD or today."""
    return f"{train_number} is running 12 minutes late on {date}"

def to_tool(fn):
    sig = inspect.signature(fn)
    props, required = {}, []
    for name, p in sig.parameters.items():
        props[name] = {"type": TYPES[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    return {"name": fn.__name__, "description": inspect.getdoc(fn),
            "input_schema": {"type": "object", "properties": props, "required": required}}

print(json.dumps(to_tool(train_status), indent=2))
