# 2.2 Humans in the loop
# Example "policy" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# An approval policy: score each action's risk, then run it, ask a person, or refuse.
RISK = {"read_order": 0, "draft_reply": 1, "send_email": 2, "issue_refund": 3, "delete_account": 4}

def decide(action, amount=0, auto_limit=500):
    r = RISK.get(action, 4)                 # unknown actions count as the riskiest
    if r >= 4:
        return "refuse: needs an admin, not an agent"
    if action == "issue_refund" and amount <= auto_limit:
        return "run (small refund, under the limit)"
    if r >= 2:
        return "ask a person"
    return "run"

for action, amount in [("read_order", 0), ("draft_reply", 0), ("send_email", 0), ("issue_refund", 300), ("issue_refund", 2400), ("delete_account", 0), ("format_disk", 0)]:
    print(action.ljust(15), str(amount).rjust(5), "->", decide(action, amount))
