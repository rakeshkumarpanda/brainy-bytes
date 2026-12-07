# 2.2 The cryptography identity needs: hashes, HMAC, signatures and base64url
# Example "b64" from the lesson.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.

# base64url turns bytes into safe text for URLs and tokens, without + / or = padding
import base64, json

header = {"alg": "HS256", "typ": "JWT"}
raw = json.dumps(header, separators=(",", ":")).encode()
std = base64.b64encode(raw).decode()
url = base64.urlsafe_b64encode(raw).decode().rstrip("=")
print("bytes:  ", len(raw))
print("base64: ", std)
print("b64url: ", url)
back = base64.urlsafe_b64decode(url + "=" * (-len(url) % 4))
print("decoded:", back.decode())
