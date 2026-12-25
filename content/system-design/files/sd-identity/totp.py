# 6.3 Login and identity: passwords, sessions, JWT, OAuth and OpenID Connect
# Example "totp" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# The six digits in an authenticator app: a shared secret, the clock and one HMAC (RFC 6238).
import hashlib
import hmac
import struct

SECRET = b"12345678901234567890"                             # the test secret of the RFC, never use it

def code(secret, step, digits=6):
    h = hmac.new(secret, struct.pack(">Q", step), hashlib.sha1).digest()
    start = h[-1] & 15                                       # the last half byte says where to look
    number = struct.unpack(">I", h[start:start + 4])[0] & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

print("test vector of the RFC at 59 s:", code(SECRET, 59 // 30, 8))

used = -1

def check(typed, now):
    global used
    for step in (now // 30, now // 30 - 1):                  # now, or one step late
        if step > used and hmac.compare_digest(typed, code(SECRET, step)):
            used = step                                      # each code opens the door once
            return True
    return False

phone = code(SECRET, 1000 // 30)
print("the app shows", phone, "at second 1000")
print("typed at 1010:", check(phone, 1010))
print("the same code again at 1012:", check(phone, 1012))
late = code(SECRET, 1030 // 30)
print("a code from 1030, typed at 1055:", check(late, 1055))
print("a code from 1000, typed at 1100:", check(phone, 1100))
