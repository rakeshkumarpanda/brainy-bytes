# 1.2 The authorization code flow and PKCE: the safe way to get tokens
# Example "redirect" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Exact redirect URI matching: the authorization server only sends codes to addresses it already knows
REGISTERED = {"https://print.example/callback"}

def ok_redirect(uri):
    return uri in REGISTERED        # exact string match, no prefixes, no wildcards

tries = [
    "https://print.example/callback",
    "https://print.example/callback/../evil",
    "https://print.example.evil.test/callback",
    "https://print.example/callback?next=https://evil.test",
]
for uri in tries:
    print("accept" if ok_redirect(uri) else "reject", uri)
