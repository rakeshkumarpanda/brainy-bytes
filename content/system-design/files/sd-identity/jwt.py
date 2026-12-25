# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Example "jwt" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A signed token by hand. Anybody can read it, but nobody without the key can change it.
import base64
import hashlib
import hmac
import json

KEY = b"a long random secret that only the server knows"

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def seal(text):
    return b64(hmac.new(KEY, text.encode(), hashlib.sha256).digest())

def sign(claims):
    body = b64(b'{"alg":"HS256","typ":"JWT"}') + "." + b64(json.dumps(claims).encode())
    return body + "." + seal(body)

def check(token, now, issuer, audience):
    body, _, sig = token.rpartition(".")
    head, payload = body.split(".")
    if json.loads(unb64(head)).get("alg") != "HS256":        # we decide the method, not the token
        return "refused: method"
    if not hmac.compare_digest(sig, seal(body)):
        return "refused: seal"
    c = json.loads(unb64(payload))                           # only now do we believe the content
    if c["iss"] != issuer or c["aud"] != audience:
        return "refused: not from there or not for us"
    if now >= c["exp"]:
        return "refused: too old"
    return f"welcome {c['sub']}"

token = sign({"iss": "login.shop", "aud": "orders", "sub": "asha", "exp": 1600})
head, payload, sig = token.split(".")
print("three parts of", len(head), len(payload), len(sig), "characters")
print("anybody can read:", unb64(payload).decode())

changed = b64(unb64(payload).replace(b"asha", b"root"))
unsigned = b64(b'{"alg":"none"}') + "." + changed + "."
for what, t, now, aud in (("as it is", token, 1000, "orders"), ("changed name", f"{head}.{changed}.{sig}", 1000, "orders"),
                          ("without a seal", unsigned, 1000, "orders"), ("at another service", token, 1000, "payments"),
                          ("later", token, 1700, "orders")):
    print(f"{what:18s} {check(t, now, 'login.shop', aud)}")
