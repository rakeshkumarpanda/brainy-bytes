# 1.1 Segmentation, firewalls and zero trust: stopping one problem from spreading
# Example "zt_policy" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A zero trust policy decision: every request is checked for who, which device, what, and context
def decide(req):
    reasons = []
    if not req["mfa"]:
        reasons.append("no strong sign in")
    if not req["device_managed"] or req["patch_days"] > 30:
        reasons.append("device not healthy")
    if req["resource"] == "payroll" and req["role"] != "hr":
        reasons.append("role not allowed")
    if req["country"] not in {"IN", "GB"}:
        reasons.append("unusual location, step up")
    return ("allow" if not reasons else "deny"), reasons

reqs = [
    {"user": "asha", "role": "hr", "mfa": True, "device_managed": True, "patch_days": 3, "resource": "payroll", "country": "IN"},
    {"user": "ravi", "role": "sales", "mfa": True, "device_managed": True, "patch_days": 2, "resource": "payroll", "country": "IN"},
    {"user": "meena", "role": "hr", "mfa": True, "device_managed": True, "patch_days": 64, "resource": "payroll", "country": "GB"},
]
for r in reqs:
    print(r["user"], "->", *decide(r))
