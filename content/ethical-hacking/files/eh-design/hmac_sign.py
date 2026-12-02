# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
# Example "hmac_sign" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Integrity for data that leaves your server and comes back (a cookie or a link): sign it with HMAC
import hmac, hashlib, base64, json

KEY = b"server-side-secret-from-a-vault"        # made up, real keys come from a secret store

def sign(data: dict) -> str:
    body = base64.urlsafe_b64encode(json.dumps(data, sort_keys=True).encode()).decode()
    tag = hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()
    return body + "." + tag

def verify(token: str):
    body, _, tag = token.rpartition(".")
    good = hmac.new(KEY, body.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(good, tag):
        return None
    return json.loads(base64.urlsafe_b64decode(body))

t = sign({"user": "ravi", "plan": "basic"})
print("signed :", t[:40] + "...")
print("verify :", verify(t))
body = base64.urlsafe_b64encode(json.dumps({"plan": "gold", "user": "ravi"}, sort_keys=True).encode()).decode()
print("edited :", verify(body + "." + t.rpartition(".")[2]), "-> the plan was changed, so the old tag no longer fits")
