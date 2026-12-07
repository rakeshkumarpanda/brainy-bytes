import hmac, hashlib, struct

def totp(secret, unix_time, digits=8, step=30):
    counter = struct.pack(">Q", unix_time // step)          # 8 byte big endian counter
    mac = hmac.new(secret, counter, hashlib.sha1).digest()
    offset = mac[-1] & 0x0F                                  # dynamic truncation
    number = int.from_bytes(mac[offset:offset + 4], "big") & 0x7FFFFFFF
    return str(number % 10 ** digits).zfill(digits)

secret = b"12345678901234567890"                            # the RFC 6238 test secret
for t in [59, 1111111109, 1234567890, 2000000000]:
    print(t, totp(secret, t))
print("6 digit code at 59:", totp(secret, 59, digits=6))
