# 2.3 CSRF and clickjacking defence: SameSite cookies, tokens, Fetch Metadata and frame-ancestors
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A Fetch Metadata policy
# Write allow(method, site). Return True if method is GET, HEAD or OPTIONS. Otherwise return True
# only if site is None, "same-origin", "same-site" or "none". Return False for anything else.
# Hint: Safe methods always pass. Unsafe ones pass only from your own site, or from clients that
# send no header.

def allow(method, site):
    # your code here
    pass


# ================================================================== task 2: Frame protection checker
# Write protected(headers). headers is a dict. Return True if the Content-Security-Policy value
# contains a part starting with "frame-ancestors", or if X-Frame-Options (any case) is DENY or
# SAMEORIGIN. Otherwise False.
# Hint: Split the CSP on its separators and look for frame-ancestors, then check X-Frame-Options.

def protected(headers):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A Fetch Metadata policy", [('allow("POST", "same-origin")', True), ('allow("POST", "cross-site")', False), ('allow("GET", "cross-site")', True), ('allow("DELETE", None)', True)]))
    results.append(check("Task 2: Frame protection checker", [('protected({"X-Frame-Options": "deny"})', True), ('protected({"Content-Security-Policy": "default-src \'self\'; frame-ancestors \'none\'"})', True), ('protected({"Content-Type": "text/html"})', False), ('protected({"X-Frame-Options": "ALLOWALL"})', False)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
