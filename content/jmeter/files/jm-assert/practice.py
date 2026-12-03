# 2.3 Assertions: check every response, not just the status code
# Practice tasks. Fill in each function, then run this file.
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
# Hint: One branch per rule.

import re

def passes(body, pattern, rule):
    # your code here
    pass


# ================================================================== task 2: Error rate
# Write error_pct(results). results is a list of True (pass) or False (fail). Return the error
# percent rounded to 2 decimals, and 0.0 for an empty list.
# Hint: Count the False values.

def error_pct(results):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Response Assertion rules", [('passes("Blue Pen", "Pen", "substring")', True), ('passes("Blue Pen", "P.n", "contains")', True), ('passes("Blue Pen", "Pen", "matches")', False), ('passes("Blue Pen", ".*Pen", "matches")', True), ('passes("Blue Pen", "Blue Pen", "equals")', True)]))
    results.append(check("Task 2: Error rate", [('error_pct([True, False, True, True])', 25.0), ('error_pct([])', 0.0), ('error_pct([False, False, True])', 66.67)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
