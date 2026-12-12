RULES = [
    ("pkce_required", True, "PKCE required for all clients"),
    ("implicit_enabled", False, "Implicit grant disabled"),
    ("password_grant_enabled", False, "Password grant disabled"),
    ("exact_redirects", True, "Exact redirect URI matching"),
    ("refresh_rotation", True, "Refresh token rotation"),
]

def audit(cfg):
    passed = 0
    for key, want, text in RULES:
        ok = cfg.get(key) == want
        passed += ok
        print(("PASS " if ok else "FAIL ") + text)
    return passed

cfg = {"pkce_required": True, "implicit_enabled": True, "password_grant_enabled": False, "exact_redirects": False, "refresh_rotation": True}
print("score:", audit(cfg), "of", len(RULES))
