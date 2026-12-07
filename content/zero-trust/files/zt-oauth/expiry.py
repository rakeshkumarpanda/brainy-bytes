def check(token, now, needed):
    if now >= token["exp"]:
        return "401 expired: use the refresh token"
    if needed not in token["scope"].split():
        return "403 insufficient_scope"
    return "200 ok"

token = {"scope": "photos.read profile", "exp": 1000}
for now, needed in [(400, "photos.read"), (400, "photos.write"), (1200, "photos.read")]:
    print(f"t={now:<5} {needed:13} -> {check(token, now, needed)}")
