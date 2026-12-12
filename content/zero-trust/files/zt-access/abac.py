def decide(user, action, resource, ctx):
    if not ctx["device_managed"]:
        return "deny: unmanaged device"
    if action == "read" and user["dept"] == resource["dept"]:
        return "permit: same department"
    if action == "read" and resource["label"] == "public":
        return "permit: public"
    if action == "approve" and "manager" in user["roles"] and resource["amount"] <= 5000:
        return "permit: manager under limit"
    return "deny: no rule matched"

ana = {"dept": "finance", "roles": ["manager"]}
cases = [
    ("read", {"dept": "finance", "label": "internal", "amount": 0}, {"device_managed": True}),
    ("read", {"dept": "hr", "label": "internal", "amount": 0}, {"device_managed": True}),
    ("approve", {"dept": "finance", "label": "internal", "amount": 9000}, {"device_managed": True}),
    ("read", {"dept": "finance", "label": "internal", "amount": 0}, {"device_managed": False}),
]
for action, res, ctx in cases:
    print(action, res["dept"], "->", decide(ana, action, res, ctx))
