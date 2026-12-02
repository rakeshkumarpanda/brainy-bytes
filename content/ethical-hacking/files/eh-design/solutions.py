# 3.2 Secure design, integrity, logging and safe error handling (OWASP A06, A08, A09, A10:2025)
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


# ================================================================== task 1: A fail closed wrapper
# Write safe_check(fn, *args). Call fn(*args). Return True only if it returns exactly True. If it
# returns anything else, or raises any exception, return False.
# Why it works: In real code also log the error with context, as the fail_closed program shows.

def safe_check(fn, *args):
    try:
        return fn(*args) is True
    except Exception:
        return False


# ================================================================== task 2: A log redactor
# Write redact(event, secret_keys). event is a dict. Return a new dict where every key in
# secret_keys has the value "[removed]", and every string value has \r and \n replaced by a space.
# Do not change the original dict.
# Why it works: This keeps logs useful without making them a second copy of your secrets.

def redact(event, secret_keys):
    out = {}
    for k, v in event.items():
        if k in secret_keys:
            out[k] = "[removed]"
        elif isinstance(v, str):
            out[k] = v.replace("\r", " ").replace("\n", " ")
        else:
            out[k] = v
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A fail closed wrapper", [('safe_check(lambda: True)', True), ('safe_check(lambda: "yes")', False), ('safe_check(lambda: 1/0)', False), ('safe_check(lambda x: x > 2, 5)', True)]))
    results.append(check("Task 2: A log redactor", [('redact({"user": "a", "password": "x"}, {"password"})', {'user': 'a', 'password': '[removed]'}), ('redact({"user": "a\\nb"}, set())', {'user': 'a b'}), ('redact({}, {"token"})', {})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
