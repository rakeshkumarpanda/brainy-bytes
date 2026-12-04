# 2.1 The numbers that matter: response time, percentiles, throughput and Little's law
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


# ================================================================== task 1: Percentile, JMeter style
# Write percentile(times, p). Sort the times, then return the value at rank k = int(p / 100 * n +
# 0.5), kept between 1 and n (ranks count from 1).
# Why it works: This is how the Aggregate Report fills its 90%, 95% and 99% columns.

def percentile(times, p):
    s = sorted(times)
    k = int(p / 100 * len(s) + 0.5)
    k = max(1, min(len(s), k))
    return s[k - 1]


# ================================================================== task 2: Users from Little's law
# Write users(x, r, z) that returns the number of virtual users needed, rounded up to a whole
# number: x times (r + z). Use math.ceil.
# Why it works: Sizing the test with Little's law is the first step of every workload model.

import math

def users(x, r, z):
    return math.ceil(x * (r + z))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Percentile, JMeter style", [('percentile([5, 1, 4, 2, 3], 50)', 3), ('percentile([10, 20, 30, 40, 50, 60, 70, 80, 90, 100], 90)', 90), ('percentile([7], 99)', 7), ('percentile([3, 1, 2], 1)', 1)]))
    results.append(check("Task 2: Users from Little's law", [('users(50, 0.5, 4.5)', 250), ('users(10, 0.3, 0)', 3), ('users(7, 1.0, 2.0)', 21)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
