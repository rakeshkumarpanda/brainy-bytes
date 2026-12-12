# 3.2 Choosing a grant: machines, TVs, phone approvals and service chains
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Pick a grant
# Write pick(person, browser, keyboard) with three booleans. No person: "client_credentials". Person
# with browser: "authorization_code". Person without browser or keyboard: "device_code". Person
# without browser but with keyboard: "device_code" too.
# Hint: Person first, then browser.

def pick(person, browser, keyboard):
    # your code here
    pass


# ================================================================== task 2: Check a client assertion
# Write ok_assertion(c, client_id, token_url, now, seen). Return True only if iss and sub equal
# client_id, aud equals token_url, now is before exp, exp - iat is at most 300, and jti is not in
# the set seen. Add jti to seen when accepting.
# Hint: Check every claim, then remember jti.

def ok_assertion(c, client_id, token_url, now, seen):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pick a grant", [('pick(False, False, False)', 'client_credentials'), ('pick(True, True, True)', 'authorization_code'), ('pick(True, False, False)', 'device_code'), ('pick(True, False, True)', 'device_code')]))
    results.append(check("Task 2: Check a client assertion", [('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, set())', True), ('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, {"j"})', False), ('ok_assertion({"iss": "a", "sub": "a", "aud": "x", "iat": 0, "exp": 60, "jti": "j"}, "a", "t", 10, set())', False), ('ok_assertion({"iss": "a", "sub": "a", "aud": "t", "iat": 0, "exp": 3600, "jti": "j"}, "a", "t", 10, set())', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
