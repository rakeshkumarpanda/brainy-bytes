# 3.1 OpenID Connect: ID tokens, the checks and safe user keys
# Example "idtoken" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# The checks an app runs on an ID token before it signs the person in (signature checked first, not shown)
def check_id_token(claims, expect):
    if claims["iss"] != expect["iss"]:
        return "wrong issuer"
    if expect["client_id"] not in (claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]]):
        return "not for this app"
    if expect["now"] >= claims["exp"]:
        return "expired"
    if claims.get("nonce") != expect["nonce"]:
        return "nonce mismatch: possible replay"
    return "sign in user " + claims["iss"] + " | " + claims["sub"]

expect = {"iss": "https://id.example", "client_id": "print-app", "now": 100, "nonce": "n-8f2a"}
good = {"iss": "https://id.example", "aud": "print-app", "exp": 400, "nonce": "n-8f2a", "sub": "248289761001"}
print(check_id_token(good, expect))
print(check_id_token({**good, "aud": "other-app"}, expect))
print(check_id_token({**good, "nonce": "old"}, expect))
