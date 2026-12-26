# 1.3 Latency numbers, percentiles and estimation
# Model solutions. Try practice.py first.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Nearest rank percentile
# Write percentile(values, p). Sort the values. Return the value at position ⌈p × n ÷ 100⌉ counting
# from 1, where n is the number of values. Use position 1 when that works out to 0.
# Why it works: Every dashboard and SLO starts with this one function.

import math


def percentile(values, p):
    ordered = sorted(values)
    rank = max(1, math.ceil(p * len(ordered) / 100))
    return ordered[rank - 1]


# ================================================================== task 2: From users to peak requests
# Write peak_qps(dau, actions_each, peak_factor). Work out the actions a day, divide by 86,400
# seconds for the average per second, multiply by the peak factor and return the result rounded to a
# whole number.
# Why it works: Peak requests per second is the first number of every design discussion.

def peak_qps(dau, actions_each, peak_factor):
    per_day = dau * actions_each
    return round(per_day / 86_400 * peak_factor)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Nearest rank percentile", [('percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 50)', 13), ('percentile([12, 14, 11, 13, 15, 12, 16, 13, 12, 14, 11, 13, 12, 15, 14, 13, 12, 480, 13, 950], 95)', 480), ('percentile([5, 1, 3], 99)', 5), ('percentile([7, 9], 0)', 7)]))
    results.append(check("Task 2: From users to peak requests", [('peak_qps(50_000_000, 2, 3)', 3472), ('peak_qps(86_400, 1, 1)', 1), ('peak_qps(1_000_000, 10, 2)', 231), ('peak_qps(200_000_000, 40, 3)', 277778)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
