# 2.1 Monitoring a live system
# Model solutions. Try practice.py first.
# From the Brainy Bytes RAG and Vector Databases subject. Run it with: python3 <this file>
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


# ================================================================== task 1: A ratio alert
# Write alert(past, today, factor) that returns True when today is greater than factor times the
# average of the list past.
# Why it works: Relative alerts adapt to normal levels.

def alert(past, today, factor):
    return today > factor * sum(past) / len(past)


# ================================================================== task 2: p95 of a list
# Write p95(values) using the nearest rank method: sort the values and return the one at position
# ceil(0.95 × n), counting from 1.
# Why it works: PostgreSQL percentile_cont interpolates instead, so small lists can differ.

import math

def p95(values):
    s = sorted(values)
    return s[math.ceil(0.95 * len(s)) - 1]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A ratio alert", [('alert([4, 5, 6], 12, 1.5)', True), ('alert([4, 5, 6], 7, 1.5)', False), ('alert([10], 15, 1.5)', False)]))
    results.append(check("Task 2: p95 of a list", [('p95(list(range(1, 21)))', 19), ('p95([5])', 5), ('p95([900, 2600, 850, 1000])', 2600)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
