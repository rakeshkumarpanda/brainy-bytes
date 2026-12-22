# 3.8 Agents and MCP inside the enterprise
# Example "approve" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Risk tiers, a policy and an approval queue for agent tool calls, with an audit line for every decision.
# The approval message is what a person would see in the chat tool the customer already uses.
ALLOW = {"get_order", "search_kb", "add_note", "refund_order", "delete_customer"}
AUTO_REFUND_LIMIT = 50          # agreed with the customer: refunds up to 50 run without a person

def tier(tool):
    if tool.startswith(("get_", "list_", "search_")):
        return "read"
    if tool.startswith(("refund_", "pay_", "credit_")):
        return "money"
    if tool.startswith(("delete_", "purge_")):
        return "delete"
    return "write"

def decide(tool, args, env):
    if tool not in ALLOW:
        return "block", "not on the allow list"
    t = tier(tool)
    if t == "read":
        return "run", "read only"
    if t == "write":
        return "run", "reversible write, audited"
    if t == "money":
        if args.get("amount", 0) <= AUTO_REFUND_LIMIT:
            return "run", f"under the {AUTO_REFUND_LIMIT} auto limit"
        return "approve", "money over the auto limit"
    return ("block", "deletes in production use the runbook") if env == "prod" else ("approve", "delete in sandbox")

queue, audit = [], []
calls = [("get_order", {"id": 7}), ("refund_order", {"id": 7, "amount": 30}),
         ("refund_order", {"id": 9, "amount": 900}), ("delete_customer", {"id": 4}), ("export_all", {})]
for n, (tool, args) in enumerate(calls, 1):
    verdict, why = decide(tool, args, env="prod")
    audit.append(f"run-12 step {n} agent=support-bot user=ana tool={tool} args={args} -> {verdict} ({why})")
    if verdict == "approve":
        queue.append(f"[Approve] [Reject]  Support bot wants {tool} {args} for ana. Reason: {why}.")
print(*audit, sep="\n")
print("\nmessages to the approvers channel:")
print(*queue, sep="\n")
