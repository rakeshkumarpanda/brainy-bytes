# 2.3 Tool calling: letting the model use your functions
# Example "guard" from the lesson.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.

# Guard rails around tools: an allow list, input checks and a human yes for risky actions
SAFE = {"search_orders", "get_order"}
RISKY = {"refund_order", "delete_account"}

def approve(name, args, human_says_yes):
    if name not in SAFE | RISKY:
        return "blocked: unknown tool"
    if name == "refund_order" and not (0 < args.get("amount", 0) <= 5000):
        return "blocked: refund amount out of range"
    if name in RISKY and not human_says_yes:
        return "waiting: needs a human to confirm"
    return "allowed"

tests = [("get_order", {"id": 7}, False), ("refund_order", {"amount": 900}, False),
         ("refund_order", {"amount": 900}, True), ("refund_order", {"amount": 90000}, True),
         ("run_shell", {"cmd": "rm -rf /"}, True)]
for name, args, yes in tests:
    print(f"{name:15s} {str(args):22s} human yes={yes!s:5s} -> {approve(name, args, yes)}")
