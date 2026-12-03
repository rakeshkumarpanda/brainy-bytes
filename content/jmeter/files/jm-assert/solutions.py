# 2.3 Assertions: check every response, not just the status code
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


# ================================================================== task 1: Response Assertion rules
# Write passes(body, pattern, rule) where rule is "substring", "contains" (regex anywhere),
# "matches" (regex whole text) or "equals". Return True or False.
# Why it works: Matches must cover the whole text, Contains anywhere.

import re

def passes(body, pattern, rule):
    if rule == "substring":
        return pattern in body
    if rule == "contains":
        return re.search(pattern, body) is not None
    if rule == "matches":
        return re.fullmatch(pattern, body) is not None
    return body == pattern


# ================================================================== task 2: Error rate
# Write error_pct(results). results is a list of True (pass) or False (fail). Return the error
# percent rounded to 2 decimals, and 0.0 for an empty list.
# Why it works: The Error % column of every JMeter report.

def error_pct(results):
    if not results:
        return 0.0
    return round(100 * results.count(False) / len(results), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Response Assertion rules", [('passes("Blue Pen", "Pen", "substring")', True), ('passes("Blue Pen", "P.n", "contains")', True), ('passes("Blue Pen", "Pen", "matches")', False), ('passes("Blue Pen", ".*Pen", "matches")', True), ('passes("Blue Pen", "Blue Pen", "equals")', True)]))
    results.append(check("Task 2: Error rate", [('error_pct([True, False, True, True])', 25.0), ('error_pct([])', 0.0), ('error_pct([False, False, True])', 66.67)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
