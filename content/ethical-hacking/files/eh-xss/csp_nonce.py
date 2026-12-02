# 2.2 Cross site scripting defence: output encoding, sanitising, CSP and Trusted Types
# Example "csp_nonce" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Build a strict Content Security Policy with a fresh nonce for every response
import secrets

def strict_csp():
    nonce = secrets.token_urlsafe(16)               # new random value per page load
    policy = "; ".join([
        f"script-src 'nonce-{nonce}' 'strict-dynamic'",
        "object-src 'none'",
        "base-uri 'none'",
        "require-trusted-types-for 'script'",
    ])
    return nonce, policy

for _ in range(2):
    nonce, policy = strict_csp()
    print("Content-Security-Policy:", policy)
    print(f'<script nonce="{nonce}" src="/app.js"></script>')
    print()
print("Only scripts carrying this response's nonce run. A script tag that sneaks into the page without it is blocked.")
