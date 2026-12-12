import hashlib, base64

def challenge(verifier):
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode().rstrip("=")

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"      # test value from RFC 7636 appendix B
c = challenge(verifier)
print("code_challenge:", c)
print("matches RFC 7636:", c == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM")
print("stolen code with a guessed verifier:", challenge("guess") == c)
