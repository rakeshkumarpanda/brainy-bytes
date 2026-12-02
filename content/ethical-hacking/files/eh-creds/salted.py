# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
# Example "salted" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Why salts matter: the same password gives different stored values (fast hash shown only for comparison)
import hashlib, secrets

pw = "sunshine2024"
print("no salt, user A:", hashlib.sha256(pw.encode()).hexdigest()[:24])
print("no salt, user B:", hashlib.sha256(pw.encode()).hexdigest()[:24], "<- identical, shared password revealed")
for user in ["A", "B"]:
    salt = secrets.token_bytes(16)
    print(f"salted,  user {user}:", hashlib.sha256(salt + pw.encode()).hexdigest()[:24], f"(salt {salt.hex()[:8]}...)")
print("Salts stop matching, but SHA-256 is still far too fast for passwords. Use a slow password hash.")
