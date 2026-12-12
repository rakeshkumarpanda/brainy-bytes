# 3.1 Sessions after sign in: cookies, timeouts, token theft and device binding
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


# ================================================================== task 1: Check cookie flags
# Write missing(header) for a Set-Cookie value such as sid=x; Path=/; Secure. Return a sorted list
# of which of "HttpOnly", "SameSite", "Secure" are missing. Count any SameSite=... as present.
# Why it works: Security scanners run this check on every response.

def missing(header):
    parts = [p.strip() for p in header.split(";")[1:]]
    have = set()
    for p in parts:
        have.add(p.split("=")[0])
    return sorted(n for n in ("HttpOnly", "SameSite", "Secure") if n not in have)


# ================================================================== task 2: When to sign in again
# Write again(aal, started, last, now) with times in minutes. AAL2 limits are 1440 total and 60
# idle, AAL3 are 720 and 15. Return "old", "idle" or "ok", checking total first.
# Why it works: These are the NIST SP 800-63B-4 limits.

def again(aal, started, last, now):
    total, idle = {"AAL2": (1440, 60), "AAL3": (720, 15)}[aal]
    if now - started >= total:
        return "old"
    if now - last >= idle:
        return "idle"
    return "ok"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Check cookie flags", [('missing("sid=x; Path=/; Secure")', ['HttpOnly', 'SameSite']), ('missing("sid=x; HttpOnly; Secure; SameSite=Lax")', []), ('missing("sid=x")', ['HttpOnly', 'SameSite', 'Secure'])]))
    results.append(check("Task 2: When to sign in again", [('again("AAL2", 0, 10, 50)', 'ok'), ('again("AAL2", 0, 1400, 1440)', 'old'), ('again("AAL3", 0, 100, 120)', 'idle'), ('again("AAL3", 0, 700, 710)', 'ok')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
