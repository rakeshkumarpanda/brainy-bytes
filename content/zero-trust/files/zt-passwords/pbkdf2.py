import hashlib, base64

def b64(b):
    return base64.b64encode(b).decode()

salt = bytes.fromhex("6a1f0c55b2e94d7ea0c3f1d26b8e7c90")  # random per user, stored next to the hash
iterations = 600_000
h = hashlib.pbkdf2_hmac("sha256", b"correct horse battery staple", salt, iterations, 32)
print("stored:", f"pbkdf2-sha256${iterations}${b64(salt)}${b64(h)[:16]}...")
again = hashlib.pbkdf2_hmac("sha256", b"correct horse battery staple", salt, iterations, 32)
wrong = hashlib.pbkdf2_hmac("sha256", b"correct horse battery stable", salt, iterations, 32)
print("right password matches:", again == h)
print("one letter off matches:", wrong == h)
