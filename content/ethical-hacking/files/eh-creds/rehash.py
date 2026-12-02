# 1.1 Password storage and credential defence: Argon2id, secrets vaults and protecting logins on computers
# Example "rehash" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Upgrading old hashes safely: verify with the old method at sign in, then store with the new one (made up records)
import hashlib, secrets

users = {"asha": ("sha1", hashlib.sha1(b"long unique phrase 42").hexdigest())}   # legacy, unsalted

def new_hash(pw):
    salt = secrets.token_bytes(16)
    return ("pbkdf2", salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, 600_000).hex())

def sign_in(user, pw):
    kind, value = users[user]
    ok = kind == "sha1" and hashlib.sha1(pw.encode()).hexdigest() == value
    if ok and kind != "pbkdf2":
        users[user] = new_hash(pw)               # upgrade while we briefly know the password
        print(f"{user}: signed in, hash upgraded from {kind} to pbkdf2")
    return ok

sign_in("asha", "long unique phrase 42")
print("now stored as:", users["asha"][0])
print("For users who never sign in again, wrap the old hash inside the new one, or force a reset.")
