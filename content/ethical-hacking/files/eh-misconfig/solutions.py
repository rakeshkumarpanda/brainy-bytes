# 1.2 Security misconfiguration and secure headers (OWASP A02:2025)
# Model solutions. Try practice.py first.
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
# Why it works: Header names are not case sensitive in HTTP, so a real checker must ignore case.

NEED = ["Strict-Transport-Security", "Content-Security-Policy", "X-Content-Type-Options", "Referrer-Policy"]

def missing(headers):
    have = {k.lower() for k in headers}
    return sorted(n for n in NEED if n.lower() not in have)


# ================================================================== task 2: Cookie flag checker
# Write cookie_issues(line) for a Set-Cookie value such as "sid=1; Path=/; Secure". Return the
# sorted list of flags missing among Secure, HttpOnly and SameSite (SameSite counts if any
# SameSite=... part is present). Ignore case.
# Why it works: Browsers apply these flags only if the server sends them, so a quick check on every
# Set-Cookie is worth it.

def cookie_issues(line):
    parts = [p.strip().lower() for p in line.split(";")[1:]]
    out = []
    if "secure" not in parts:
        out.append("Secure")
    if "httponly" not in parts:
        out.append("HttpOnly")
    if not any(p.startswith("samesite=") for p in parts):
        out.append("SameSite")
    return sorted(out)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count missing headers", [('missing({})', ['Content-Security-Policy', 'Referrer-Policy', 'Strict-Transport-Security', 'X-Content-Type-Options']), ('missing({"strict-transport-security": "max-age=1", "content-security-policy": "x"})', ['Referrer-Policy', 'X-Content-Type-Options']), ('missing({"Strict-Transport-Security": "a", "Content-Security-Policy": "b", "X-Content-Type-Options": "c", "Referrer-Policy": "d"})', [])]))
    results.append(check("Task 2: Cookie flag checker", [('cookie_issues("sid=1; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('cookie_issues("sid=1; secure; httponly; samesite=Lax")', []), ('cookie_issues("sid=1")', ['HttpOnly', 'SameSite', 'Secure'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
