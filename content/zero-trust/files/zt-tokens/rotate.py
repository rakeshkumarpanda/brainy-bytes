family = {"active": "rt-1", "used": set(), "revoked": False}

def refresh(rt):
    if family["revoked"]:
        return "family revoked: sign in again"
    if rt in family["used"]:
        family["revoked"] = True
        return "REUSE of " + rt + ": revoke everything"
    if rt != family["active"]:
        return "unknown token"
    family["used"].add(rt)
    n = int(rt.split("-")[1]) + 1
    family["active"] = f"rt-{n}"
    return "ok, new refresh token " + family["active"]

print("app  :", refresh("rt-1"))
print("app  :", refresh("rt-2"))
print("thief:", refresh("rt-2"))
print("app  :", refresh("rt-3"))
