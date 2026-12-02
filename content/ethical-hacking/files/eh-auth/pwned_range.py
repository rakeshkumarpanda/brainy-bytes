# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
# Example "pwned_range" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# How a breached password check can work without sending the password anywhere (k-anonymity, as used by the
# Have I Been Pwned range API). This demo uses a tiny made up "server" list instead of the real service.
import hashlib

def sha1(s):
    return hashlib.sha1(s.encode()).hexdigest().upper()

server_db = {sha1(p): n for p, n in [("password123", 2_500_000), ("sunshine2024", 9_000), ("letmein", 1_000_000)]}

def server_range(prefix):                       # the server only ever sees 5 hex characters
    return {h[5:]: n for h, n in server_db.items() if h.startswith(prefix)}

def times_seen(password):
    h = sha1(password)
    prefix, suffix = h[:5], h[5:]
    return server_range(prefix).get(suffix, 0)  # the match happens on the user's side

for pw in ["password123", "sunshine2024", "a long unique sentence of my own"]:
    n = times_seen(pw)
    print(f"{pw!r:36} -> {'seen ' + str(n) + ' times: choose another' if n else 'not found in breaches'}")
