# 2.2 REST API testing with JSON
# Model solutions. Try practice.py first.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: The right status code
# Write expected_code(method, ok). For a successful call (ok is True) return 200 for GET, PUT and
# PATCH, 201 for POST and 204 for DELETE. When ok is False return 400.
# Why it works: The same table your assertions use.

def expected_code(method, ok):
    if not ok:
        return 400
    return {"POST": 201, "DELETE": 204}.get(method, 200)


# ================================================================== task 2: A Basic header
# Write basic_header(user, password). Return the text Basic followed by the base64 of user:password.
# Why it works: Base64 is not encryption. Basic login is safe only over HTTPS.

import base64

def basic_header(user, password):
    return "Basic " + base64.b64encode(f"{user}:{password}".encode()).decode()


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The right status code", [('expected_code("POST", True)', 201), ('expected_code("DELETE", True)', 204), ('expected_code("PUT", False)', 400)]))
    results.append(check("Task 2: A Basic header", [('basic_header("admin", "secret")', 'Basic YWRtaW46c2VjcmV0'), ('basic_header("a", "b")', 'Basic YTpi')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
