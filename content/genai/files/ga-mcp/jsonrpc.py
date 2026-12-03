# 2.1 The Model Context Protocol (MCP)
# Example "jsonrpc" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# A tiny MCP style server in one file: JSON-RPC 2.0 requests in, responses out
import json

TOOLS = {
    "get_forecast": {"description": "Tomorrow's forecast for a city",
                     "run": lambda a: {"Kochi": "Rain, 27 C", "Pune": "Clear, 31 C"}.get(a["city"], "unknown city")},
}

def handle(req):
    if "id" not in req:                       # a notification: no reply
        return None
    rid, method = req["id"], req["method"]
    if method == "tools/list":
        listing = [{"name": n, "description": t["description"]} for n, t in TOOLS.items()]
        return {"jsonrpc": "2.0", "id": rid, "result": {"tools": listing}}
    if method == "tools/call":
        tool = TOOLS.get(req["params"]["name"])
        if tool is None:
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Unknown tool"}}
        text = tool["run"](req["params"]["arguments"])
        return {"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": text}]}}
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}

for req in [{"jsonrpc": "2.0", "id": 1, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_forecast", "arguments": {"city": "Kochi"}}},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "book_taxi", "arguments": {}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}]:
    print("client:", json.dumps(req))
    print("server:", json.dumps(handle(req)))
