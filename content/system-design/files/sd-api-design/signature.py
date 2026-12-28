# 6.1 API design: REST, GraphQL, gRPC and webhooks
# Example "signature" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# How a receiver checks that a webhook is real, whole and fresh. The sender and the receiver share a secret.
import hashlib
import hmac

SECRET = b"whsec_demo_only"

def sign(body, now):
    text = f"{now}.".encode() + body                          # the time is a part of what is signed
    return f"t={now},v1={hmac.new(SECRET, text, hashlib.sha256).hexdigest()}"

handled = set()

def receive(header, body, event_id, now):
    parts = dict(p.split("=", 1) for p in header.split(","))
    right = hmac.new(SECRET, f"{parts['t']}.".encode() + body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(right, parts["v1"]):           # takes equally long wherever the first difference is
        return "400 wrong signature"
    if abs(now - int(parts["t"])) > 300:
        return "400 too old"
    if event_id in handled:
        return "200 already handled"
    handled.add(event_id)
    return "200 put into the queue"

body = b'{"id":"evt_1","type":"order.paid","amount":500}'
header = sign(body, 1000)
print(header[:30] + "...")
print("the real one        :", receive(header, body, "evt_1", 1002))
print("sent again          :", receive(sign(body, 1060), body, "evt_1", 1061))
print("amount changed      :", receive(header, body.replace(b"500", b"900"), "evt_1", 1002))
print("one space added     :", receive(header, body.replace(b":", b": "), "evt_1", 1002))
print("replayed an hour on :", receive(header, body, "evt_1", 4600))
print("new time, old seal  :", receive(header.replace("t=1000", "t=4600"), body, "evt_1", 4600))
