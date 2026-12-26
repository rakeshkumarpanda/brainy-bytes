# 2.4 Object and blob storage
# Example "presign" from the lesson.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.

# A signed address: the app writes a permission into the URL, and the store checks it without asking the app.
import hashlib
import hmac

SECRET = b"known to the app and the store only"


def sign(method, key, max_bytes, expires):
    text = f"{method} {key} {max_bytes} {expires}"
    return hmac.new(SECRET, text.encode(), hashlib.sha256).hexdigest()[:16]


def make_url(method, key, max_bytes, now, seconds):
    expires = now + seconds
    return {"method": method, "key": key, "max": max_bytes, "expires": expires,
            "sig": sign(method, key, max_bytes, expires)}


def store_check(url, method, size, now):
    good = sign(method, url["key"], url["max"], url["expires"])
    if not hmac.compare_digest(good, url["sig"]):
        return "403 wrong signature"
    if now > url["expires"]:
        return "403 too late"
    if size > url["max"]:
        return "413 too large"
    return "200 stored"


url = make_url("PUT", "users/17/cat.jpg", 5_000_000, now=1000, seconds=300)
print("signature", url["sig"])
print("as agreed        ", store_check(url, "PUT", 2_000_000, now=1100))
print("ten minutes later", store_check(url, "PUT", 2_000_000, now=1600))
print("a huge file      ", store_check(url, "PUT", 9_000_000, now=1100))
print("DELETE instead   ", store_check(url, "DELETE", 0, now=1100))
print("other user's file", store_check({**url, "key": "users/18/cat.jpg"}, "PUT", 2_000_000, now=1100))
print("longer time      ", store_check({**url, "expires": 9999}, "PUT", 2_000_000, now=1600))
