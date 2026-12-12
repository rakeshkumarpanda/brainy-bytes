# 2.1 WebAuthn: the standard behind passkeys and security keys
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


# ================================================================== task 1: Read the flags byte
# Write flags(b) for a number from 0 to 255. Return a list of the names that are set, in this order:
# "UP" (1), "UV" (4), "BE" (8), "BS" (16), "AT" (64), "ED" (128).
# Why it works: Servers read these bits on every sign in.

def flags(b):
    names = [("UP", 1), ("UV", 4), ("BE", 8), ("BS", 16), ("AT", 64), ("ED", 128)]
    return [n for n, bit in names if b & bit]


# ================================================================== task 2: Check clientDataJSON
# Write verify_client(cd, challenge, origin). cd is a JSON string. Return "ok" if type is
# "webauthn.get", challenge matches and origin matches exactly. Otherwise return the first failing
# field name: "type", "challenge" or "origin".
# Why it works: Exact comparison matters. A prefix match would accept a.example.evil.test.

import json

def verify_client(cd, challenge, origin):
    c = json.loads(cd)
    if c.get("type") != "webauthn.get":
        return "type"
    if c.get("challenge") != challenge:
        return "challenge"
    if c.get("origin") != origin:
        return "origin"
    return "ok"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read the flags byte", [('flags(0x1D)', ['UP', 'UV', 'BE', 'BS']), ('flags(0x45)', ['UP', 'UV', 'AT']), ('flags(0)', [])]))
    results.append(check("Task 2: Check clientDataJSON", [('verify_client(\'{"type": "webauthn.get", "challenge": "c1", "origin": "https://a.example"}\', "c1", "https://a.example")', 'ok'), ('verify_client(\'{"type": "webauthn.create", "challenge": "c1", "origin": "https://a.example"}\', "c1", "https://a.example")', 'type'), ('verify_client(\'{"type": "webauthn.get", "challenge": "c1", "origin": "https://a.example.evil.test"}\', "c1", "https://a.example")', 'origin'), ('verify_client(\'{"type": "webauthn.get", "challenge": "c0", "origin": "https://a.example"}\', "c1", "https://a.example")', 'challenge')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
