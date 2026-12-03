# 2.3 Tool calling: letting the model use your functions
# Example "dispatch" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tool definition is a name, a description and a JSON schema. Your code keeps the real function.
TOOLS = [{
    "name": "get_weather",
    "description": "Current temperature in Celsius for a city.",
    "input_schema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]},
}]
FAKE_TEMPS = {"Delhi": 31, "Tokyo": 14}          # made up data for the demo

def get_weather(city):
    if city not in FAKE_TEMPS:
        raise ValueError(f"unknown city {city}")
    return {"city": city, "temp_c": FAKE_TEMPS[city]}

REGISTRY = {"get_weather": get_weather}

def run_tool(block):
    """Turn a tool_use block from the model into a tool_result block."""
    try:
        out = REGISTRY[block["name"]](**block["input"])
        return {"type": "tool_result", "tool_use_id": block["id"], "content": str(out)}
    except Exception as e:
        return {"type": "tool_result", "tool_use_id": block["id"], "content": str(e), "is_error": True}

print(run_tool({"type": "tool_use", "id": "toolu_01", "name": "get_weather", "input": {"city": "Delhi"}}))
print(run_tool({"type": "tool_use", "id": "toolu_02", "name": "get_weather", "input": {"city": "Atlantis"}}))
