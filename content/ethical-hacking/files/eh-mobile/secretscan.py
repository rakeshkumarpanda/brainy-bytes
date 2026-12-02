# 2.1 Mobile app defence: MASVS, secrets, safe storage, network security and testing
# Example "secretscan" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Scan strings pulled from your own app build for secrets that should never ship (made up strings)
import re
PATTERNS = {"cloud access key id": r"AKIA[0-9A-Z]{16}", "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
            "generic api key": r"api[_-]?key\s*[:=]\s*\S{12,}", "database url with password": r"\w+://\w+:[^@\s]+@"}
strings = ["Welcome back!", "https://api.shop.example/v2", "AKIAEXAMPLE000000000",
           "api_key = sk_test_0000EXAMPLE0000", "postgres://app:Winter2026@db.shop.example/main",
           "-----BEGIN RSA PRIVATE KEY-----"]
for s in strings:
    hits = [name for name, rx in PATTERNS.items() if re.search(rx, s)]
    if hits:
        print("FOUND", ", ".join(hits), "->", s[:24] + "...")
print("Fix: keep secrets on the server, give the app short lived tokens, and rotate anything that already shipped.")
