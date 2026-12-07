import base64, hashlib, hmac, json

def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

SECRET = b"demo-secret-use-32-random-bytes!"

def sign(payload):
    head = b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    body = b64u(json.dumps(payload, separators=(",", ":")).encode())
    sig = b64u(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return f"{head}.{body}.{sig}"

def verify(token):
    head, body, sig = token.split(".")
    good = b64u(hmac.new(SECRET, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return hmac.compare_digest(sig, good)

t = sign({"sub": "ana", "role": "student"})
print("token  :", t[:40] + "...")
print("valid  :", verify(t))
head, body, sig = t.split(".")
fake_body = b64u(json.dumps({"sub": "ana", "role": "teacher"}, separators=(",", ":")).encode())
print("changed:", verify(f"{head}.{fake_body}.{sig}"))
