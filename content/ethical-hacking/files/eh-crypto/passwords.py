# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
# Example "passwords" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Salts make equal passwords look different, and slow hashing makes each guess cost more (fixed salts for a stable demo)
import hashlib
users = [("asha", b"Sunshine1", bytes.fromhex("a1b2c3d4e5f60718")), ("ben", b"Sunshine1", bytes.fromhex("0f1e2d3c4b5a6978"))]
for name, pw, salt in users:
    fast = hashlib.sha1(pw).hexdigest()[:12]
    slow = hashlib.pbkdf2_hmac("sha256", pw, salt, 600_000).hex()[:12]
    print(f"{name:5} unsalted SHA-1 {fast}   PBKDF2 600k with salt {slow}")
print("Same password, same SHA-1. With salts the stored values differ. Argon2id is the first choice where available.")
