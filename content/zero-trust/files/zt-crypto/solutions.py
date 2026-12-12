# 2.2 The cryptography identity needs: hashes, HMAC, signatures and base64url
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


# ================================================================== task 1: Encode with base64url
# Write b64url(text) that encodes the UTF-8 bytes of text with URL safe base64 and removes any =
# padding at the end.
# Why it works: JWT headers, payloads and signatures are all base64url without padding.

import base64

def b64url(text):
    return base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")


# ================================================================== task 2: Compare without an early exit
# Write same(a, b) for two strings. Return False at once if the lengths differ. Otherwise look at
# every position and build a number with diff |= ord(x) ^ ord(y), then return whether diff is 0. Do
# not stop early at the first difference.
# Why it works: This is the idea behind constant time comparison. In real code use
# hmac.compare_digest.

def same(a, b):
    if len(a) != len(b):
        return False
    diff = 0
    for x, y in zip(a, b):
        diff |= ord(x) ^ ord(y)
    return diff == 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Encode with base64url", [('b64url("hi")', 'aGk'), ('b64url("??>")', 'Pz8-'), ('b64url("")', '')]))
    results.append(check("Task 2: Compare without an early exit", [('same("abc", "abc")', True), ('same("abc", "abd")', False), ('same("ab", "abc")', False), ('same("", "")', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
