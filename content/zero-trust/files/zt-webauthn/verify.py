# 2.1 WebAuthn: the standard behind passkeys and security keys
# Example "verify" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# What a server checks in clientDataJSON before it even looks at the signature
import json, base64

def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

challenge = b64url(b"server-made-random-challenge-0042")   # the server made this and remembers it
EXPECTED_ORIGIN = "https://login.example"

def check(client_data_json):
    c = json.loads(client_data_json)
    if c["type"] != "webauthn.get":
        return "wrong ceremony type"
    if c["challenge"] != challenge:
        return "challenge does not match (replay or mix up)"
    if c["origin"] != EXPECTED_ORIGIN:
        return "wrong origin: " + c["origin"]
    return "ok, now verify the signature"

real = json.dumps({"type": "webauthn.get", "challenge": challenge, "origin": "https://login.example"})
fake = json.dumps({"type": "webauthn.get", "challenge": challenge, "origin": "https://login-example.test"})
old = json.dumps({"type": "webauthn.get", "challenge": b64url(b"yesterday"), "origin": "https://login.example"})
for name, cd in [("real site", real), ("look alike site", fake), ("replayed", old)]:
    print(f"{name:16} {check(cd)}")
