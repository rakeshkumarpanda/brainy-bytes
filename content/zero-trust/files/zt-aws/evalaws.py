def evaluate(r):
    if r["explicit_deny"]:
        return "DENY: explicit deny"
    for layer in ("scp", "rcp"):
        if not r[layer]:
            return f"DENY: {layer.upper()} does not allow"
    if not (r["identity"] or r["resource"]):
        return "DENY: no allow in identity or resource policy"
    for layer in ("boundary", "session"):
        if r[layer] is False:
            return f"DENY: {layer} does not allow"
    return "ALLOW"

base = {"explicit_deny": False, "scp": True, "rcp": True, "identity": True, "resource": False, "boundary": None, "session": None}
print(evaluate(base))
print(evaluate({**base, "scp": False}))
print(evaluate({**base, "identity": False}))
print(evaluate({**base, "boundary": False}))
print(evaluate({**base, "explicit_deny": True}))
