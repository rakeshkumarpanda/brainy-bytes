# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Example "fetch_meta" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# Resource isolation policy with Fetch Metadata headers (based on the web.dev guidance)
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

def allow(method, sec_fetch_site, sec_fetch_mode=None, sec_fetch_dest=None):
    if sec_fetch_site is None:                   # old browser or non browser client: fall back to other checks
        return True
    if sec_fetch_site in ("same-origin", "same-site", "none"):
        return True                              # "none" means the user typed the address or used a bookmark
    if method == "GET" and sec_fetch_mode == "navigate" and sec_fetch_dest not in ("object", "embed"):
        return True                              # plain links from other sites still work
    return False

tests = [("POST", "same-origin"), ("POST", "cross-site"), ("GET", "cross-site", "navigate", "document"),
         ("GET", "cross-site", "no-cors", "image"), ("POST", None)]
for t in tests:
    print(f"{str(t):52} -> {'allow' if allow(*t) else 'refuse'}")
