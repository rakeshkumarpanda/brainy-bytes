# 1.1 Passwords done right: NIST SP 800-63B-4, safe storage and leak checks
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


# ================================================================== task 1: A NIST length check
# Write ok_length(pw, mfa). Return True if pw has at least 8 characters when mfa is True, or at
# least 15 when mfa is False.
# Why it works: Length is the rule NIST keeps. Composition rules are gone.

def ok_length(pw, mfa):
    return len(pw) >= (8 if mfa else 15)


# ================================================================== task 2: Split a SHA-1 hash
# Write split(pw). Hash pw with SHA-1, write it as upper case hex, and return a tuple (first 5
# characters, the rest).
# Why it works: Only the first part ever leaves the computer.

import hashlib

def split(pw):
    h = hashlib.sha1(pw.encode()).hexdigest().upper()
    return (h[:5], h[5:])


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A NIST length check", [('ok_length("abcdefgh", True)', True), ('ok_length("abcdefgh", False)', False), ('ok_length("a" * 15, False)', True), ('ok_length("abc", True)', False)]))
    results.append(check("Task 2: Split a SHA-1 hash", [('split("password")', ['5BAA6', '1E4C9B93F3F0682250B6CF8331B7EE68FD8']), ('len(split("x")[1])', 35)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
