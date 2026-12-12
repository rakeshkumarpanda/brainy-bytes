# 1.2 The authorization code flow and PKCE: the safe way to get tokens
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


# ================================================================== task 1: Make a PKCE challenge
# Write challenge(verifier) returning base64url(SHA-256(verifier)) with no = padding.
# Why it works: The first test is the RFC 7636 appendix B value.

import hashlib, base64

def challenge(verifier):
    d = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(d).decode().rstrip("=")


# ================================================================== task 2: Check a redirect URI
# Write redirect_ok(registered, uri). registered is a list. Return "ok" only on an exact match.
# Otherwise return "reject".
# Why it works: Exact matching is required by RFC 9700.

def redirect_ok(registered, uri):
    return "ok" if uri in registered else "reject"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Make a PKCE challenge", [('challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")', 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM'), ('len(challenge("x" * 43))', 43)]))
    results.append(check("Task 2: Check a redirect URI", [('redirect_ok(["https://a.example/cb"], "https://a.example/cb")', 'ok'), ('redirect_ok(["https://a.example/cb"], "https://a.example/cb/x")', 'reject'), ('redirect_ok(["https://a.example/cb"], "https://a.example.evil.test/cb")', 'reject')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
