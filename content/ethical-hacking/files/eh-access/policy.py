# 1.1 Access control and IDOR defence (OWASP A01:2025, with SSRF)
# Example "policy" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# One shared policy function that every endpoint calls (deny by default)
ALLOW = {"view": {"customer", "support", "admin"}, "edit": {"customer", "admin"}, "delete": {"admin"}}

def can(user, action, obj):
    if user is None:
        return False, "not signed in"
    if user["role"] not in ALLOW.get(action, set()):      # unknown actions are refused
        return False, "role may not " + action
    if user["tenant"] != obj["tenant"]:
        return False, "different tenant"
    if user["role"] == "customer" and obj["owner"] != user["name"]:
        return False, "not the owner"
    return True, "ok"

order = {"id": 1002, "owner": "asha", "tenant": "shop"}
people = [None, {"name": "asha", "role": "customer", "tenant": "shop"},
          {"name": "ravi", "role": "customer", "tenant": "shop"},
          {"name": "meena", "role": "support", "tenant": "shop"},
          {"name": "priya", "role": "admin", "tenant": "other"}]
for u in people:
    who = u["name"] if u else "anonymous"
    row = [f"{a}:{'Y' if can(u, a, order)[0] else '-'}" for a in ("view", "edit", "delete", "refund")]
    print(f"{who:10s}", "  ".join(row))
