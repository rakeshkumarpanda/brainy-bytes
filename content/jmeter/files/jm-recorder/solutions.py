# 1.3 Record a script with the HTTP(S) Test Script Recorder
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


# ================================================================== task 1: Filter recorded URLs
# Write kept(urls, patterns). Return the URLs that match none of the regular expressions (use
# re.fullmatch).
# Why it works: This is what URL Patterns to Exclude does.

import re

def kept(urls, patterns):
    return [u for u in urls if not any(re.fullmatch(p, u) for p in patterns)]


# ================================================================== task 2: Find values to correlate
# Write dynamic(run1, run2). Each is a dictionary of parameter name to value from two recordings of
# the same journey. Return a sorted list of names whose value changed. Those need correlation.
# Why it works: Recording twice and comparing is a classic way to find dynamic values.

def dynamic(run1, run2):
    return sorted(k for k in run1 if run1[k] != run2.get(k))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Filter recorded URLs", [('kept(["/", "/a.css", "/login"], [r".*\\.css"])', ['/', '/login']), ('kept(["/x.png"], [r".*\\.(png|svg)"])', []), ('kept(["/"], [])', ['/'])]))
    results.append(check("Task 2: Find values to correlate", [('dynamic({"csrf": "a1", "username": "asha"}, {"csrf": "b7", "username": "asha"})', ['csrf']), ('dynamic({"q": "pen"}, {"q": "pen"})', []), ('dynamic({"sid": "1", "cart": "C1"}, {"sid": "2", "cart": "C9"})', ['cart', 'sid'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
