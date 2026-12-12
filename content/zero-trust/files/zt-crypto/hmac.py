import hmac, hashlib, base64

def b64url(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

key = b"school-shared-secret-2026"
msg = b"user=ana&role=student"
tag = b64url(hmac.new(key, msg, hashlib.sha256).digest())
print("seal:", tag)
for m in [b"user=ana&role=student", b"user=ana&role=teacher"]:
    ok = hmac.compare_digest(tag, b64url(hmac.new(key, m, hashlib.sha256).digest()))
    print(m.decode(), "->", "valid" if ok else "CHANGED")
