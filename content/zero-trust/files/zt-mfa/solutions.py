# 1.2 MFA and one time codes: factors, TOTP, push fatigue and assurance levels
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


# ================================================================== task 1: Is it MFA?
# Write is_mfa(kinds). kinds is a list of words like "know", "have", "are". Return True if there are
# at least two different kinds.
# Why it works: Counting kinds, not items, is the whole rule.

def is_mfa(kinds):
    return len(set(kinds)) >= 2


# ================================================================== task 2: Compute a TOTP code
# Write totp(secret, t, digits) with secret as bytes, using HMAC-SHA1, a 30 second step, an 8 byte
# big endian counter and dynamic truncation, as in the lesson. Return the code as a string padded
# with zeros.
# Why it works: Your code now matches RFC 6238 Appendix B.

import hmac, hashlib, struct

def totp(secret, t, digits):
    mac = hmac.new(secret, struct.pack(">Q", t // 30), hashlib.sha1).digest()
    o = mac[-1] & 0x0F
    n = int.from_bytes(mac[o:o + 4], "big") & 0x7FFFFFFF
    return str(n % 10 ** digits).zfill(digits)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Is it MFA?", [('is_mfa(["know", "have"])', True), ('is_mfa(["know", "know"])', False), ('is_mfa([])', False), ('is_mfa(["are", "have", "have"])', True)]))
    results.append(check("Task 2: Compute a TOTP code", [('totp(b"12345678901234567890", 59, 8)', '94287082'), ('totp(b"12345678901234567890", 1111111109, 8)', '07081804'), ('totp(b"12345678901234567890", 59, 6)', '287082')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
