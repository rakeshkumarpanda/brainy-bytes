# 2.2 Agent and tool security: least privilege for AI that acts
# Example "policy" from the lesson.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A policy engine between the agent and its tools: allow, ask a human, or deny
POLICY = {
    "search_docs": {"mode": "allow"},
    "read_ticket": {"mode": "allow"},
    "issue_refund": {"mode": "limit", "max": 2000},
    "send_email": {"mode": "ask"},
    "delete_records": {"mode": "deny"},
}

def decide(tool, args):
    rule = POLICY.get(tool, {"mode": "deny"})          # unknown tools are denied
    if rule["mode"] == "limit":
        return "allow" if args.get("amount", 0) <= rule["max"] else "ask"
    return rule["mode"]

calls = [("search_docs", {}), ("issue_refund", {"amount": 1500}), ("issue_refund", {"amount": 9000}),
         ("send_email", {"to": "customer"}), ("delete_records", {}), ("run_shell", {})]
for tool, args in calls:
    print(f"{tool:15s} {str(args):18s} -> {decide(tool, args)}")
