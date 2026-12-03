# 1.2 Guardrails and LLM security
# Example "perms" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Excessive agency defence: allow list, limits and human approval for risky actions
POLICY = {"search_orders": "auto", "send_email": "human", "issue_refund": "limit", "delete_account": "deny"}
REFUND_LIMIT = 2000

def decide(tool, amount=0):
    rule = POLICY.get(tool, "deny")              # unknown tools are denied by default
    if rule == "limit":
        return "auto" if amount <= REFUND_LIMIT else "human"
    return rule

for call in [("search_orders", 0), ("issue_refund", 1500), ("issue_refund", 9000), ("send_email", 0), ("delete_account", 0), ("run_shell", 0)]:
    print(f"{call[0]:15s} {call[1]:5d} -> {decide(*call)}")
