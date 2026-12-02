# 2.2 DNS and email defence: SPF, DKIM, DMARC, MTA-STS and protecting your domains
# Example "dkim_idea" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# The idea behind DKIM: sign with a private key, anyone can check with the public key published in DNS.
# Real DKIM uses RSA or Ed25519. This teaching version uses an HMAC only to show "changed content fails".
import hmac, hashlib, base64

SIGNING_KEY = b"held-only-by-the-shop"        # stands in for the private key

def sign(headers_and_body: str) -> str:
    return base64.b64encode(hmac.new(SIGNING_KEY, headers_and_body.encode(), hashlib.sha256).digest()).decode()

msg = "From: billing@shop.example\nSubject: Your invoice\n\nTotal: 1,250 rupees"
sig = sign(msg)
changed = msg.replace("1,250", "12,500")
print("original verifies:", hmac.compare_digest(sig, sign(msg)))
print("changed verifies :", hmac.compare_digest(sig, sign(changed)))
