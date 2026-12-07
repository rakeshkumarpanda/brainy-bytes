# 2.2 JSON Web Tokens: claims, signatures, classic mistakes and signing keys
# Example "decode" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# Anyone can read a JWT: the payload is only base64url, not encrypted
import base64, json

token = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9"
         ".eyJzdWIiOiJhbmEiLCJyb2xlIjoic3R1ZGVudCIsImV4cCI6MTgwMDAwMDAwMH0"
         ".signature-goes-here")

def part(p):
    p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))

header, payload, sig = token.split(".")
print("header :", part(header))
print("payload:", part(payload))
print("reading it proves nothing. Only checking the signature does.")
