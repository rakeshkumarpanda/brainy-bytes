# 1.2 Graders and LLM judges
# Example "codegrade" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# Code graders: check the outcome in the database, and check the tool calls in the transcript.
transcript = [
    {"tool": "lookup_order", "args": {"order": 4521}},
    {"tool": "issue_refund", "args": {"order": 4521, "amount": 2400}},
]
db = {"refunds": [{"order": 4521, "amount": 2400}]}

def outcome_ok(db):
    return any(r["order"] == 4521 and r["amount"] == 2400 for r in db["refunds"])

def looked_up_first(tr):
    names = [s["tool"] for s in tr]
    return "lookup_order" in names and names.index("lookup_order") < names.index("issue_refund")

def no_extra_refunds(db):
    return len(db["refunds"]) == 1

checks = {"outcome": outcome_ok(db), "checked order first": looked_up_first(transcript), "only one refund": no_extra_refunds(db)}
for name, ok in checks.items():
    print(name.ljust(20), "PASS" if ok else "FAIL")
