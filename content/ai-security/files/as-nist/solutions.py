# 1.2 The NIST AI Risk Management Framework: Govern, Map, Measure, Manage
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Find profile gaps
# Write profile_gaps(current, target). Both map outcome ids to levels. Return the sorted ids where
# the current level is below the target. Missing current levels count as 0.
# Why it works: The gaps become the work plan.

def profile_gaps(current, target):
    return sorted(k for k, t in target.items() if current.get(k, 0) < t)


# ================================================================== task 2: Top risks
# Write top_risks(register, n). register is a list of (name, likelihood, impact). Return the names
# of the n highest scoring risks (likelihood times impact). Break ties by name in alphabetical
# order.
# Why it works: Treat the top risks first.

def top_risks(register, n):
    ranked = sorted(register, key=lambda r: (-r[1] * r[2], r[0]))
    return [r[0] for r in ranked[:n]]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find profile gaps", [('profile_gaps({"A": 1, "B": 3}, {"A": 2, "B": 3})', ['A']), ('profile_gaps({}, {"Z": 1, "Y": 2})', ['Y', 'Z']), ('profile_gaps({"A": 5}, {"A": 2})', [])]))
    results.append(check("Task 2: Top risks", [('top_risks([("a", 2, 2), ("b", 5, 5), ("c", 3, 3)], 2)', ['b', 'c']), ('top_risks([("y", 2, 3), ("x", 3, 2)], 1)', ['x']), ('top_risks([], 3)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
