# 1.2 Security misconfiguration and secure headers (OWASP A02:2025)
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


# ================================================================== task 1: Count missing headers
# Write missing(headers). headers is a dict whose keys may be in any letter case. Return the sorted
# list of these names that are absent (compare without case): Strict-Transport-Security,
# Content-Security-Policy, X-Content-Type-Options, Referrer-Policy.
# Hint: Lower case the keys you have, then test each needed name in lower case.

NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    # your code here
    pass


# ================================================================== task 2: Cookie flag checker
# Write cookie_issues(line) for a Set-Cookie value such as "sid=1; Path=/; Secure". Return the
# sorted list of flags missing among Secure, HttpOnly and SameSite (SameSite counts if any
# SameSite=... part is present). Ignore case.
# Hint: Split on the separator, skip the first part (the name and value), lower case the rest.

def cookie_issues(line):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count missing headers", [('missing({})', ['Content-Security-Policy', 'Referrer-Policy', 'Strict-Transport-Security', 'X-Content-Type-Options']), ('missing({"strict-transport-security": "max-age=1", "content-security-policy": "x"})', ['Referrer-Policy', 'X-Content-Type-Options']), ('missing({"Strict-Transport-Security": "a", "Content-Security-Policy": "b", "X-Content-Type-Options": "c", "Referrer-Policy": "d"})', [])]))
    results.append(check("Task 2: Cookie flag checker", [('cookie_issues("sid=1; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('cookie_issues("sid=1; secure; httponly; samesite=Lax")', []), ('cookie_issues("sid=1")', ['HttpOnly', 'SameSite', 'Secure'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
