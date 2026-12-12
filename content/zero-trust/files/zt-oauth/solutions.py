# 1.1 What OAuth is: roles, scopes, access tokens and refresh tokens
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


# ================================================================== task 1: Check a scope
# Write has_scope(scope, needed). scope is a space separated string. Return True if needed is one of
# the words exactly.
# Why it works: A substring check would wrongly accept photos for photos.read.

def has_scope(scope, needed):
    return needed in scope.split()


# ================================================================== task 2: Pick the HTTP answer
# Write answer(token, now, needed). token is None or a dict with "exp" and "scope". Return 401 if
# token is None or expired (now at or after exp), 403 if the scope is missing, else 200.
# Why it works: RFC 6750 uses 401 for invalid tokens and 403 for insufficient scope.

def answer(token, now, needed):
    if token is None or now >= token["exp"]:
        return 401
    if needed not in token["scope"].split():
        return 403
    return 200


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check a scope", [('has_scope("photos.read profile", "photos.read")', True), ('has_scope("photos.read", "photos")', False), ('has_scope("", "profile")', False)]))
    results.append(check("Task 2: Pick the HTTP answer", [('answer(None, 5, "a")', 401), ('answer({"exp": 10, "scope": "a b"}, 10, "a")', 401), ('answer({"exp": 10, "scope": "a b"}, 5, "c")', 403), ('answer({"exp": 10, "scope": "a b"}, 5, "b")', 200)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
