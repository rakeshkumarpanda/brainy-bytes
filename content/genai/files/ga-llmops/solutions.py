# 1.3 LLMOps: running LLM apps
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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
# Write p95(values). Sort the values. Use the nearest rank method: rank = ceil(0.95 × n), and return
# the value at that rank (1 based).
# Why it works: Monitoring tools compute the same number over a moving time window.

import math

def p95(values):
    s = sorted(values)
    rank = math.ceil(0.95 * len(s))
    return s[rank - 1]


# ================================================================== task 2: Cost with prompt caching
# Write cachecost(prefix, question, calls, price). price is dollars per million input tokens. The
# first call writes the cache at 1.25 times price for the prefix. Every later call reads the prefix
# at 0.05 times price. Every call also pays full price for the question tokens. Return the total in
# dollars rounded to 4 decimals.
# Why it works: Real hit rates are below 100 percent, so measure cache reads in the usage fields.

def cachecost(prefix, question, calls, price):
    p = price / 1_000_000
    write = prefix * p * 1.25
    reads = (calls - 1) * prefix * p * 0.05
    fresh = calls * question * p
    return round(write + reads + fresh, 4)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Nearest rank percentile", [('p95([820, 760, 910, 1250, 700, 880, 790, 3100, 840, 950, 730, 860, 1020, 770, 2400, 810, 900, 760, 980, 850])', 2400), ('p95([5])', 5), ('p95(list(range(1, 101)))', 95)]))
    results.append(check("Task 2: Cost with prompt caching", [('cachecost(6000, 200, 10000, 4)', 20.0288), ('cachecost(1000, 100, 1, 2)', 0.0027), ('cachecost(0, 100, 10, 1)', 0.001)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
