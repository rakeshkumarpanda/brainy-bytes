# 2.2 JSON Web Tokens: claims, signatures, classic mistakes and signing keys
# Model solutions. Try practice.py first.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


# ------------------------------------------------------------------ the checker
# check(tests) runs each test and says PASS or FAIL. A test is a pair: the call to make and the answer we expect.
import json


def check(name, tests):
    passed = 0
    for call, expected in tests:
        try:
            got = eval(call)
        except Exception as error:
            got = "error: " + type(error).__name__ + ": " + str(error)
        if json.dumps(got, sort_keys=True, default=repr) == json.dumps(expected, sort_keys=True, default=repr):
            passed = passed + 1
            print("  PASS", call)
        else:
            print("  FAIL", call, "expected", repr(expected), "but got", repr(got))
    print(name + ":", passed, "of", len(tests), "tests pass")
    return passed == len(tests)


# ================================================================== task 1: Decode the payload
# Write payload(token) that returns the decoded JSON payload (the middle part) as a dict. Add =
# padding before decoding.
# Why it works: Decoding is not verifying. Never trust a payload before the signature check.

import base64, json

def payload(token):
    p = token.split(".")[1]
    p += "=" * (-len(p) % 4)
    return json.loads(base64.urlsafe_b64decode(p))


# ================================================================== task 2: A safe verify
# Write verify(token, secret) for HS256. Read the header. If its alg is not exactly "HS256", return
# False. Otherwise compute the HMAC over head.body with secret (bytes) and compare it with the
# signature using hmac.compare_digest.
# Why it works: Refusing alg none and anything else unexpected is the first rule of RFC 8725.

import base64, hashlib, hmac, json

def b64u(b):
    return base64.urlsafe_b64encode(b).decode().rstrip("=")

def verify(token, secret):
    head, body, sig = token.split(".")
    h = head + "=" * (-len(head) % 4)
    if json.loads(base64.urlsafe_b64decode(h)).get("alg") != "HS256":
        return False
    good = b64u(hmac.new(secret, f"{head}.{body}".encode(), hashlib.sha256).digest())
    return hmac.compare_digest(sig, good)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Decode the payload", [('payload("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ.x")', {'sub': 'ana'}), ('payload("a.eyJleHAiOjF9.b")["exp"]', 1)]))
    results.append(check("Task 2: A safe verify", [('verify("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ." + b64u(hmac.new(b"k", b"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ", hashlib.sha256).digest()), b"k")', True), ('verify("eyJhbGciOiJub25lIn0.eyJzdWIiOiJhbmEifQ.", b"k")', False), ('verify("eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJib2IifQ." + b64u(hmac.new(b"k", b"eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiJhbmEifQ", hashlib.sha256).digest()), b"k")', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
