# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
# Example "pbkdf2" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# A slow, salted password hash with Python's standard library: PBKDF2-HMAC-SHA256 at the OWASP 600,000 iterations
import hashlib, hmac, secrets, time

ITER = 600_000

def hash_password(pw: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, ITER)
    return f"pbkdf2_sha256${ITER}${salt.hex()}${dk.hex()}"

def verify(pw: str, stored: str) -> bool:
    _, it, salt_hex, dk_hex = stored.split("$")
    dk = hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt_hex), int(it))
    return hmac.compare_digest(dk.hex(), dk_hex)        # constant time comparison

t = time.perf_counter()
stored = hash_password("correct horse battery staple")
print("stored:", stored[:60] + "...")
print(f"one hash took about {time.perf_counter() - t:.2f} s here, which is fine once per sign in")
print("right password:", verify("correct horse battery staple", stored))
print("wrong password:", verify("correct horse battery stapler", stored))
