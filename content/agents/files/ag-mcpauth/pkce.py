# 2.1 MCP authorization and security
# Example "pkce" from the lesson.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.

# PKCE: the client keeps a secret verifier and sends only its hash (the challenge) when you sign in.
import hashlib, base64

def s256(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()

verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"   # example from RFC 7636, normally random
challenge = s256(verifier)
print("sent to /authorize:", challenge)

# Later, at /token, the authorization server checks the verifier against the challenge it saw.
print("real client:", s256(verifier) == challenge)
print("thief with only the code:", s256("guessed-verifier") == challenge)
