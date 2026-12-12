# 3.1 OpenID Connect: ID tokens, the checks and safe user keys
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


# ================================================================== task 1: Validate ID token claims
# Write validate(c, iss, client_id, now, nonce). Return the first failing name among "iss", "aud",
# "exp", "nonce", else "ok". aud may be a string or a list.
# Why it works: These are the core checks from OpenID Connect Core section 3.1.3.7.

def validate(c, iss, client_id, now, nonce):
    if c["iss"] != iss:
        return "iss"
    aud = c["aud"] if isinstance(c["aud"], list) else [c["aud"]]
    if client_id not in aud:
        return "aud"
    if now >= c["exp"]:
        return "exp"
    if c.get("nonce") != nonce:
        return "nonce"
    return "ok"


# ================================================================== task 2: A stable account key
# Write user_key(c) that returns iss + "|" + sub from the claims dict, ignoring email.
# Why it works: Email changes. iss plus sub does not.

def user_key(c):
    return c["iss"] + "|" + c["sub"]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Validate ID token claims", [('validate({"iss": "i", "aud": "a", "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'ok'), ('validate({"iss": "x", "aud": "a", "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'iss'), ('validate({"iss": "i", "aud": ["b", "a"], "exp": 9, "nonce": "n"}, "i", "a", 5, "n")', 'ok'), ('validate({"iss": "i", "aud": "a", "exp": 9, "nonce": "m"}, "i", "a", 5, "n")', 'nonce'), ('validate({"iss": "i", "aud": "a", "exp": 5, "nonce": "n"}, "i", "a", 5, "n")', 'exp')]))
    results.append(check("Task 2: A stable account key", [('user_key({"iss": "https://id.example", "sub": "7", "email": "a@b.example"})', 'https://id.example|7'), ('user_key({"iss": "x", "sub": "1"})', 'x|1')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
