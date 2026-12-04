# 2.1 Workload models: users, mix, pacing and arrivals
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


# ================================================================== task 1: Count the mix
# Write mix(paths). Each item is a path like /api/products?q=bag. Drop the part after ?, count each
# path, and return a dictionary of path to percent of the total, rounded to 1 decimal.
# Why it works: The first step of every workload model.

def mix(paths):
    counts = {}
    for p in paths:
        k = p.split("?")[0]
        counts[k] = counts.get(k, 0) + 1
    total = len(paths)
    return {k: round(100 * n / total, 1) for k, n in counts.items()}


# ================================================================== task 2: Orders to threads
# Write threads(orders_per_hour, pages, response_s, think_s). Return the number of threads needed,
# rounded up to a whole number.
# Why it works: The heart of every capacity plan.

import math

def threads(orders_per_hour, pages, response_s, think_s):
    x = orders_per_hour * pages / 3600
    return math.ceil(round(x * (response_s + think_s), 6))


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Count the mix", [('mix(["/", "/", "/api/products?q=a", "/api/products?q=b"])', {'/': 50.0, '/api/products': 50.0}), ('mix(["/a", "/b", "/b", "/b"])', {'/a': 25.0, '/b': 75.0})]))
    results.append(check("Task 2: Orders to threads", [('threads(1800, 6, 0.4, 5)', 17), ('threads(3600, 1, 1, 0)', 1), ('threads(36000, 5, 0.5, 4.5)', 250)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
