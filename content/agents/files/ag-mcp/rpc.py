# 1.1 MCP: one standard plug for tools
# Example "rpc" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# A tiny MCP style server: JSON-RPC 2.0 messages in, JSON-RPC answers out.
TOOLS = {
    "get_forecast": {"description": "Rain chance for a city tomorrow",
                     "inputSchema": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}},
}
RAIN = {"kochi": 80, "jaipur": 5}

def handle(msg):
    if msg["method"] == "tools/list":
        listed = [{"name": n, **spec} for n, spec in TOOLS.items()]
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"tools": listed}}
    if msg["method"] == "tools/call":
        city = msg["params"]["arguments"]["city"].lower()
        text = str(RAIN.get(city, 50)) + "% chance of rain"
        return {"jsonrpc": "2.0", "id": msg["id"], "result": {"content": [{"type": "text", "text": text}]}}
    return {"jsonrpc": "2.0", "id": msg["id"], "error": {"code": -32601, "message": "Method not found"}}

print(handle({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})["result"]["tools"][0]["name"])
print(handle({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
              "params": {"name": "get_forecast", "arguments": {"city": "Kochi"}}})["result"])
print(handle({"jsonrpc": "2.0", "id": 3, "method": "pizza/order"})["error"])
