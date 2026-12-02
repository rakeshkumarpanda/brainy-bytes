# 1.1 Purple team exercises: plan, run harmless tests, measure and improve
# Model solutions. Try practice.py first.
# From the Brainy Bytes Ethical Hacking (Defence) subject. Run it with: python3 <this file>
# Everything here works on made up data on your own computer. Only test systems you own or are allowed to test.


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


# ================================================================== task 1: A coverage scorer
# Write score(results). Each result is (name, logged, alerted, handled) with booleans. Return a
# dictionary with the counts of logged, alerted and handled, using the keys "logged", "alerted" and
# "handled".
# Why it works: These three numbers are the headline of every exercise report.

def score(results):
    return {"logged": sum(r[1] for r in results), "alerted": sum(r[2] for r in results), "handled": sum(r[3] for r in results)}


# ================================================================== task 2: A gap prioritiser
# Write order(gaps). Each gap is (name, weight, effort). Return the names sorted by weight divided
# by effort, highest first. When two are equal, keep alphabetical order of names.
# Why it works: Doing the most valuable fixes first keeps momentum.

def order(gaps):
    return [g[0] for g in sorted(gaps, key=lambda g: (-g[1] / g[2], g[0]))]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A coverage scorer", [('score([("a", True, True, False), ("b", False, False, False)])', {'logged': 1, 'alerted': 1, 'handled': 0}), ('score([])', {'logged': 0, 'alerted': 0, 'handled': 0})]))
    results.append(check("Task 2: A gap prioritiser", [('order([("a", 3, 1), ("b", 5, 3), ("c", 4, 2)])', ['a', 'c', 'b']), ('order([("y", 2, 1), ("x", 4, 2)])', ['x', 'y']), ('order([])', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
