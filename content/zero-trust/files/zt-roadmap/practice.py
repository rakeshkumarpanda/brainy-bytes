# 3.2 The zero trust roadmap: protect surfaces, waves, metrics and people
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Zero Trust and Cloud Identity subject. Run it with: python3 <this file>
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


# ================================================================== task 1: Rank a backlog
# Write rank(items). items is a list of tuples (name, risk, weeks). Return the names sorted by risk
# divided by weeks, highest first.
# Hint: Sort with a key.

def rank(items):
    # your code here
    pass


# ================================================================== task 2: Risk carried over a year
# Write carried(start, drops). start is the risk today. drops is a list of risk removed in each
# quarter, in order. Return the sum of the risk left at the end of each quarter.
# Hint: A running total.

def carried(start, drops):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Rank a backlog", [('rank([("a", 10, 5), ("b", 30, 3), ("c", 8, 1)])', ['b', 'c', 'a']), ('rank([("x", 4, 2)])', ['x'])]))
    results.append(check("Task 2: Risk carried over a year", [('carried(83, [13, 7, 5, 3])', 246), ('carried(83, [3, 13, 7, 5])', 262), ('carried(10, [])', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
