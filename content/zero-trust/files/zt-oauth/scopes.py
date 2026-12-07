# 1.1 What OAuth is: roles, scopes, access tokens and refresh tokens
# Example "scopes" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# A resource server checks the scopes inside a token before doing anything
token = {"sub": "ana", "client_id": "photo-printer", "scope": "photos.read"}

def allowed(token, needed):
    granted = set(token["scope"].split())
    return needed in granted

requests = [("GET /photos", "photos.read"), ("DELETE /photos/7", "photos.write"), ("GET /contacts", "contacts.read")]
for what, needed in requests:
    verdict = "allow" if allowed(token, needed) else "403 insufficient_scope"
    print(f"{what:18} needs {needed:14} -> {verdict}")
