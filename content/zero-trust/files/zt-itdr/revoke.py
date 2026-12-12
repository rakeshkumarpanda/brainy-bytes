tokens = [
    {"kind": "session cookie", "issued": 100, "bound_to_device": False},
    {"kind": "refresh token", "issued": 120, "bound_to_device": True},
    {"kind": "access token", "issued": 190, "bound_to_device": False},
]
reset_at, revoke_all = 150, False

for t in tokens:
    if revoke_all or t["issued"] >= reset_at:
        state = "valid (new or reissued)" if t["issued"] >= reset_at else "revoked"
    else:
        state = "STILL VALID: revoke it"
    print(f"{t['kind']:15} issued {t['issued']}: {state}")
