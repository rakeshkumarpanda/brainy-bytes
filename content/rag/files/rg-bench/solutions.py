# 2.2 Benchmarks: recall, speed and cost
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


# ================================================================== task 1: Average recall at k
# Write mean_recall(found_lists, truth_lists, k). For each pair, compute the share of the first k of
# truth found in the first k of found. Return the average, rounded to 3 decimals.
# Why it works: This is the number every ANN benchmark reports.

def mean_recall(found_lists, truth_lists, k):
    vals = [len(set(f[:k]) & set(t[:k])) / k for f, t in zip(found_lists, truth_lists)]
    return round(sum(vals) / len(vals), 3)


# ================================================================== task 2: Nearest rank percentile
# Write percentile(values, p). Sort the values and return the item at rank ceil(p / 100 × n),
# counting from 1. Use math.ceil.
# Why it works: The nearest rank method always returns a real measured value.

import math

def percentile(values, p):
    s = sorted(values)
    rank = max(1, math.ceil(p / 100 * len(s)))
    return s[rank - 1]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Average recall at k", [('mean_recall([[1, 2, 3]], [[1, 2, 4]], 3)', 0.667), ('mean_recall([[1, 2], [5, 6]], [[1, 2], [6, 7]], 2)', 0.75), ('mean_recall([[9]], [[9]], 1)', 1.0)]))
    results.append(check("Task 2: Nearest rank percentile", [('percentile([5, 1, 4, 2, 3], 50)', 3), ('percentile([5, 1, 4, 2, 3], 100)', 5), ('percentile(list(range(1, 101)), 95)', 95)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
