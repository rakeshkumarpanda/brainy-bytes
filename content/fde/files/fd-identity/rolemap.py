# 4.2 SSO, provisioning and service accounts
# Example "rolemap" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Map identity provider groups to app roles. Deny by default and flag risky results.
MAPPING = {
    "APP-Claims-Readers": "viewer",
    "APP-Claims-Agents": "agent",
    "APP-Claims-Admins": "admin",
}

users = {
    "priya@bank.example": ["Staff-All", "APP-Claims-Agents"],
    "omar@bank.example": ["Staff-All"],
    "lee@bank.example": ["APP-Claims-Agents", "APP-Claims-Admins", "APP-Claims-Readers"],
}

def roles_for(groups):
    return sorted({MAPPING[g] for g in groups if g in MAPPING})

for user, groups in users.items():
    roles = roles_for(groups)
    if not roles:
        verdict = "no role, sign in is refused"
    elif "admin" in roles and len(roles) > 1:
        verdict = "admin plus other roles, ask the owner to split them"
    elif "admin" in roles:
        verdict = "admin, needs a named approver"
    else:
        verdict = "ok"
    print(f"{user:20s} {', '.join(roles) or 'none':22s} {verdict}")
