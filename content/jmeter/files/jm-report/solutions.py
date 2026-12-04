# 1.2 The HTML dashboard report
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


# ================================================================== task 1: APDEX
# Write apdex(times, t, f). times holds numbers in ms and the text "ERR" for failures. Return the
# APDEX score rounded to 3 places.
# Why it works: Errors fall in neither bucket, so they pull the score down.

def apdex(times, t, f):
    sat = sum(1 for x in times if x != "ERR" and x <= t)
    tol = sum(1 for x in times if x != "ERR" and t < x <= f)
    return round((sat + tol / 2) / len(times), 3)


# ================================================================== task 2: A percentile
# Write percentile(times, p). Sort the times and return the value at position ceil(p / 100 × n),
# counting from 1. This is the nearest rank method.
# Why it works: JMeter uses a slightly different method with interpolation, so its numbers can have
# decimals, like 22.85.

import math

def percentile(times, p):
    s = sorted(times)
    k = max(1, math.ceil(p / 100 * len(s)))
    return s[k - 1]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: APDEX", [('apdex([100, 600, 2000, "ERR"], 500, 1500)', 0.375), ('apdex([100, 200], 500, 1500)', 1.0)]))
    results.append(check("Task 2: A percentile", [('percentile([5, 1, 4, 2, 3], 90)', 5), ('percentile([10, 20, 30, 40], 50)', 20)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
