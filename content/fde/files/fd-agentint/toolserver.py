# 3.8 Agents and MCP inside the enterprise
# Example "toolserver" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.
# This program reads input. Type these lines when it asks:
#   {"jsonrpc": "2.0", "id": 1, "method": "tools/list"}
#   {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_ticket", "arguments": {"id": "T-1"}, "user": "ana"}}
#   {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "close_ticket", "arguments": {"id": "T-1"}, "user": "ana"}}
#   {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "drop_database", "arguments": {}, "user": "ana"}}

# A minimal MCP style tool server for a made up ticket system: JSON-RPC 2.0 messages, one per line,
# read from standard input. Read tools first. The one write tool is listed but needs approval.
import json, sys

TICKETS = {"T-1": {"title": "VPN drops every hour", "status": "open"},
           "T-2": {"title": "Printer on floor 3", "status": "open"}}
TOOLS = {
    "get_ticket":   {"tier": "read",  "description": "Read one ticket by id"},
    "list_tickets": {"tier": "read",  "description": "List open tickets"},
    "close_ticket": {"tier": "write", "description": "Close a ticket (needs approval)"},
}
AUDIT = []

def call(name, args, user):
    if name not in TOOLS:
        return {"error": f"unknown tool {name}"}
    AUDIT.append(f"{user} {name} {json.dumps(args, sort_keys=True)} tier={TOOLS[name]['tier']}")
    if TOOLS[name]["tier"] != "read":
        return {"status": "queued for approval", "approver": "it-service-desk"}
    if name == "get_ticket":
        return TICKETS.get(args.get("id"), {"error": "no such ticket"})
    return [k for k, t in TICKETS.items() if t["status"] == "open"]

for line in sys.stdin:
    req = json.loads(line)
    if req["method"] == "tools/list":
        result = [{"name": n, "description": t["description"]} for n, t in TOOLS.items()]
    else:
        p = req["params"]
        result = call(p["name"], p.get("arguments", {}), p.get("user", "unknown"))
    print(json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result}))
print("audit:", *AUDIT, sep="\n  ")
