# 2.5 Scope, estimates and the statement of work
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: PERT expected days
# Write pert(best, likely, worst) that returns the PERT expected value (best + 4 × likely + worst) /
# 6, rounded to one decimal place with round(x, 1).
# Why it works: One formula used the same way by every person on the team keeps estimates
# comparable.

def pert(best, likely, worst):
    return round((best + 4 * likely + worst) / 6, 1)


# ================================================================== task 2: Has the AI feature passed?
# Write meets(correct, n, target). Let p = correct / n and lower = p − 1.96 × the square root of p ×
# (1 − p) / n. Return "accept" if lower is at least target. Otherwise return "more data" if p is at
# least target, else "reject". Use math.sqrt.
# Why it works: Writing the sample size into the rule stops a lucky small test from being signed
# off.

import math

def meets(correct, n, target):
    p = correct / n
    lower = p - 1.96 * math.sqrt(p * (1 - p) / n)
    if lower >= target:
        return "accept"
    if p >= target:
        return "more data"
    return "reject"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: PERT expected days", [('pert(2, 4, 12)', 5.0), ('pert(3, 5, 15)', 6.3), ('pert(1, 1, 1)', 1.0), ('pert(4, 6, 12)', 6.7)]))
    results.append(check("Task 2: Has the AI feature passed?", [('meets(184, 200, 0.88)', 'accept'), ('meets(180, 200, 0.88)', 'more data'), ('meets(170, 200, 0.88)', 'reject'), ('meets(920, 1000, 0.9)', 'accept'), ('meets(46, 50, 0.9)', 'more data')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
