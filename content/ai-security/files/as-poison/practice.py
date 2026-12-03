# 1.2 Data poisoning and backdoors: guarding what models learn from
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Verify dataset hashes
# Write changed(approved, current). Both map file names to hash strings. Return a sorted list of
# names whose current hash differs from the approved one, or that are missing from approved.
# Hint: dict.get returns None for missing names.

def changed(approved, current):
    # your code here
    pass


# ================================================================== task 2: Flag suspicious labels
# Write suspicious(points, labels, k). points is a list of (x, y) pairs. For each point, find its k
# nearest other points by straight line distance. Return the indexes of points where fewer than half
# of those neighbours share its label.
# Hint: Sort the other points by distance and count agreeing labels.

import math

def suspicious(points, labels, k):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Verify dataset hashes", [('changed({"a": "1", "b": "2"}, {"a": "1", "b": "9"})', ['b']), ('changed({"a": "1"}, {"a": "1", "c": "3"})', ['c']), ('changed({}, {})', [])]))
    results.append(check("Task 2: Flag suspicious labels", [('suspicious([(0, 0), (0, 1), (1, 0), (5, 5), (0.5, 0.5)], [0, 0, 0, 1, 1], 3)', [3, 4]), ('suspicious([(0, 0), (1, 1)], [0, 0], 1)', []), ('suspicious([(0, 0), (0, 1), (9, 9), (9, 8)], [0, 1, 1, 1], 1)', [0, 1])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
