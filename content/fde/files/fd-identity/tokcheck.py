# 4.2 SSO, provisioning and service accounts
# Example "tokcheck" from the lesson.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.

# Check a signed token the way an app must: key id, signature, issuer, audience and time.
# HMAC stands in for the RSA or EC signatures real identity providers use, so it runs with the standard library.
import base64, hmac, hashlib, json

def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

def unb64(text):
    return base64.urlsafe_b64decode(text + "=" * (-len(text) % 4))

def sign(claims, kid, keys):
    head = b64(json.dumps({"alg": "HS256", "kid": kid}).encode())
    body = b64(json.dumps(claims).encode())
    mac = hmac.new(keys[kid], f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{b64(mac)}"

def verify(token, keys, issuer, audience, now, skew=300):
    head, body, mac = token.split(".")
    kid = json.loads(unb64(head))["kid"]
    if kid not in keys:
        return f"refused: no key matches kid {kid}, refresh the key set"
    good = hmac.new(keys[kid], f"{head}.{body}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(good, unb64(mac)):
        return "refused: bad signature"
    c = json.loads(unb64(body))
    if c["iss"] != issuer:
        return "refused: wrong issuer"
    if c["aud"] != audience:
        return f"refused: audience is {c['aud']}, not {audience}"
    if now > c["exp"] + skew:
        return "refused: expired"
    if c["iat"] > now + skew:
        return "refused: issued in the future, check the server clock"
    return f"accepted: {c['sub']} with groups {c['groups']}"

IDP_KEYS = {"k1": b"old-key", "k2": b"new-key"}
claims = {"iss": "https://login.bank.example", "aud": "claims-app", "sub": "priya",
          "iat": 1000, "exp": 4600, "groups": ["APP-Claims-Agents"]}
token = sign(claims, "k2", IDP_KEYS)
print("App with a fresh key set:  ", verify(token, IDP_KEYS, "https://login.bank.example", "claims-app", 2000))
print("App that cached only k1:   ", verify(token, {"k1": b"old-key"}, "https://login.bank.example", "claims-app", 2000))
print("Token meant for another app:", verify(token, IDP_KEYS, "https://login.bank.example", "hr-app", 2000))
print("Server clock 10 minutes slow:", verify(token, IDP_KEYS, "https://login.bank.example", "claims-app", 400))
