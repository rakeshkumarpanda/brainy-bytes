# 2.1 MCP authorization and security
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Compute a PKCE challenge
# Write challenge(verifier) that returns the S256 code challenge: the SHA 256 digest of the
# verifier’s bytes, encoded as base64url with the trailing = padding removed.
# Why it works: The first test is the official example from RFC 7636.

import hashlib, base64

def challenge(verifier):
    digest = hashlib.sha256(verifier.encode()).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


# ================================================================== task 2: Validate a token
# Write accept(token, me, issuer, now, scope). token is a dict with "iss", "aud", "exp" and "scope"
# (space separated). Check in this order and return the first failure: "wrong issuer", "wrong
# audience", "expired" (exp is less than or equal to now), "missing scope". If all pass return "ok".
# Why it works: Real servers also check the signature first, usually with a JWT library or by asking
# the authorization server.

def accept(token, me, issuer, now, scope):
    if token["iss"] != issuer:
        return "wrong issuer"
    if token["aud"] != me:
        return "wrong audience"
    if token["exp"] <= now:
        return "expired"
    if scope not in token["scope"].split():
        return "missing scope"
    return "ok"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Compute a PKCE challenge", [('challenge("dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk")', 'E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM'), ('len(challenge("a" * 43))', 43)]))
    results.append(check("Task 2: Validate a token", [('accept({"iss": "A", "aud": "M", "exp": 100, "scope": "read write"}, "M", "A", 50, "write")', 'ok'), ('accept({"iss": "B", "aud": "X", "exp": 10, "scope": ""}, "M", "A", 50, "read")', 'wrong issuer'), ('accept({"iss": "A", "aud": "X", "exp": 100, "scope": "read"}, "M", "A", 50, "read")', 'wrong audience'), ('accept({"iss": "A", "aud": "M", "exp": 50, "scope": "read"}, "M", "A", 50, "read")', 'expired'), ('accept({"iss": "A", "aud": "M", "exp": 99, "scope": "read"}, "M", "A", 50, "write")', 'missing scope')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
