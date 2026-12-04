# 4.1 JMeter in the cloud: engines, Kubernetes, Azure and AWS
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


# ================================================================== task 1: Plan the engines
# Write plan(users, per_engine). Return a tuple (engines, threads): the fewest engines so that no
# engine runs more than per_engine threads, and the threads each engine runs (round up) so that the
# total is at least users.
# Why it works: Spreading evenly keeps every engine equally busy.

import math

def plan(users, per_engine):
    engines = math.ceil(users / per_engine)
    return engines, math.ceil(users / engines)


# ================================================================== task 2: Merge engine results
# Write merge(files). files is a list of lists of CSV lines, each starting with the same header.
# Return one list with the header once, then every data line in order.
# Why it works: Then jmeter -g builds one dashboard.

def merge(files):
    out = list(files[0])
    for f in files[1:]:
        out += f[1:]
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Plan the engines", [('plan(1000, 250)', (4, 250)), ('plan(1001, 250)', (5, 201)), ('plan(100, 250)', (1, 100))]))
    results.append(check("Task 2: Merge engine results", [('merge([["h", "a"], ["h", "b", "c"]])', ['h', 'a', 'b', 'c']), ('merge([["h"]])', ['h']), ('merge([["h", "1"], ["h"], ["h", "2"]])', ['h', '1', '2'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
