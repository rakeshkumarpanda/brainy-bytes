# 2.1 Tokens in depth: audience, introspection, DPoP, rotation and exchange
# Example "aud" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# An API must check the audience: a token made for one API must not work on another
def accept(token, me, now):
    if token["aud"] != me:
        return "reject: token is for " + token["aud"]
    if now >= token["exp"]:
        return "reject: expired"
    return "accept"

t = {"iss": "https://id.example", "aud": "https://photos.example", "exp": 900, "scope": "photos.read"}
print("photos API :", accept(t, "https://photos.example", 100))
print("payroll API:", accept(t, "https://payroll.example", 100))
print("photos later:", accept(t, "https://photos.example", 1000))
