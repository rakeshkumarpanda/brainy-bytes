# 3.1 Authentication and session defence: passwords, MFA, passkeys and safe sessions (OWASP A07:2025)
# Example "totp" from the lesson.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.

# One time codes (TOTP, RFC 6238) from first principles, with a made up shared secret
import hmac, hashlib, struct

def totp(secret: bytes, unix_time: int, step=30, digits=6):
    counter = unix_time // step                                  # changes every 30 seconds
    mac = hmac.new(secret, struct.pack(">Q", counter), hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                      # dynamic truncation
    code = (struct.unpack(">I", mac[offset:offset + 4])[0] & 0x7FFFFFFF) % 10 ** digits
    return str(code).zfill(digits)

secret = b"12345678901234567890"                                 # the RFC 6238 test secret
for t in [59, 1111111109, 1111111111]:
    print(f"time {t:>10} -> code {totp(secret, t, digits=8)}")
print("RFC 6238 lists 94287082, 07081804 and 14050471 for these times with SHA-1 and 8 digits.")
