# 6.4 Authorization in an architecture: gateways, mTLS, roles and relations
# Example "passport" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# Who is asking, on whose behalf, and for which service? A small letter that is rewritten at each step.
import hashlib
import hmac
import json

KEYS = {"gateway": b"g", "orders": b"o", "prices": b"p"}          # one key for each sender, toys here
CALLERS = {"orders": {"gateway"}, "prices": {"orders"}, "payments": {"orders"}}

def letter(sender, to, user, scope, now):
    body = json.dumps({"from": sender, "to": to, "user": user, "scope": scope, "exp": now + 60}, sort_keys=True)
    return body, hmac.new(KEYS[sender], body.encode(), hashlib.sha256).hexdigest()

def accept(me, needs, message, now):
    body, seal = message
    c = json.loads(body)
    if not hmac.compare_digest(seal, hmac.new(KEYS[c["from"]], body.encode(), hashlib.sha256).hexdigest()):
        return "refused: seal"
    if c["to"] != me:
        return "refused: written to " + c["to"]
    if c["from"] not in CALLERS[me]:
        return f"refused: {c['from']} may not call {me}"
    if now >= c["exp"]:
        return "refused: too old"
    if needs not in c["scope"]:
        return "refused: no right for " + needs
    return f"ok, {c['from']} asks for {c['user']}"

first = letter("gateway", "orders", "asha", ["orders.read", "pay"], 0)
print("orders:              ", accept("orders", "orders.read", first, 1))
second = letter("orders", "payments", "asha", ["pay"], 1)          # a new letter with fewer rights
print("payments:            ", accept("payments", "pay", second, 2))
print("the first one reused:", accept("payments", "pay", first, 2))
print("prices tries to pay: ", accept("payments", "pay", letter("prices", "payments", "asha", ["pay"], 2), 3))
print("a changed name:      ", accept("payments", "pay", (second[0].replace("asha", "ben"), second[1]), 3))
print("two minutes later:   ", accept("payments", "pay", second, 121))
