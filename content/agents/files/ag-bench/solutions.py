# 1.3 Benchmarks and what they mean
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Agents and Agentic Workflows subject. Run it with: python3 <this file>
# It runs offline with plain Python. Every model in it is a small scripted stand in, so no API key is needed.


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


# ================================================================== task 1: Error bar of a score
# Write error_bar(score, n). Return 1.96 times the square root of score times (1 minus score)
# divided by n, rounded to 3 decimals.
# Why it works: Always report a benchmark score with its error bar.

import math

def error_bar(score, n):
    return round(1.96 * math.sqrt(score * (1 - score) / n), 3)


# ================================================================== task 2: Is the gap real?
# Write real_gap(a, b, n). Two agents scored a and b on the same n tasks. The noise is 1.96 times
# the square root of (a(1 minus a) + b(1 minus b)) / n. Return True if the absolute difference is
# greater than the noise.
# Why it works: Small gaps on small benchmarks are usually noise.

import math

def real_gap(a, b, n):
    noise = 1.96 * math.sqrt((a * (1 - a) + b * (1 - b)) / n)
    return abs(a - b) > noise


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Error bar of a score", [('error_bar(0.5, 100)', 0.098), ('error_bar(0.65, 500)', 0.042), ('error_bar(1.0, 50)', 0.0)]))
    results.append(check("Task 2: Is the gap real?", [('real_gap(0.62, 0.68, 50)', False), ('real_gap(0.62, 0.68, 1000)', True), ('real_gap(0.5, 0.7, 50)', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
