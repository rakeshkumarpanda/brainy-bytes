# 2.2 Timers: think time, pacing and target rates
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


# ================================================================== task 1: Request rate of a closed workload
# Write rate(users, think_ms, resp_ms) that returns requests per second, rounded to 1 decimal.
# Why it works: This is why think time changes the load so much.

def rate(users, think_ms, resp_ms):
    return round(users * 1000 / (think_ms + resp_ms), 1)


# ================================================================== task 2: Users needed
# Write users_needed(rps, think_s, resp_s) that returns the whole number of users needed, rounding
# up.
# Why it works: Add a margin for slow responses during the test.

import math

def users_needed(rps, think_s, resp_s):
    return math.ceil(rps * (think_s + resp_s) - 1e-9)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Request rate of a closed workload", [('rate(50, 0, 200)', 250.0), ('rate(100, 4500, 500)', 20.0), ('rate(10, 1000, 1000)', 5.0)]))
    results.append(check("Task 2: Users needed", [('users_needed(20, 3, 0.5)', 70), ('users_needed(10, 1, 0.25)', 13), ('users_needed(1, 0, 0.1)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
