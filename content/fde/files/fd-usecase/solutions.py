# 2.3 Choosing the use case and the business case
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Payback months
# Write payback(build, saving, run). saving and run are monthly amounts. If saving minus run is 0 or
# less, return "never". Otherwise return build divided by the net monthly saving, rounded to one
# decimal place with round(x, 1).
# Why it works: A sponsor reads the payback first, so compute it the same way every time.

def payback(build, saving, run):
    net = saving - run
    if net <= 0:
        return "never"
    return round(build / net, 1)


# ================================================================== task 2: Pick the first use case
# Write first(cases, gate). cases is a list of (name, value, feasible, data) tuples. Keep only cases
# whose data is at least gate. Return the name with the highest value times feasible. On a tie, keep
# the one that comes first in the list. If no case passes the gate, return "fix data first".
# Why it works: The data gate first, then the score: the same order a sponsor can follow.

def first(cases, gate):
    ready = [c for c in cases if c[3] >= gate]
    if not ready:
        return "fix data first"
    best = ready[0]
    for c in ready[1:]:
        if c[1] * c[2] > best[1] * best[2]:
            best = c
    return best[0]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Payback months", [('payback(120000, 13000, 3000)', 12.0), ('payback(90000, 1000, 1500)', 'never'), ('payback(50000, 8000, 0)', 6.2), ('payback(10, 5, 5)', 'never')]))
    results.append(check("Task 2: Pick the first use case", [('first([("a", 8, 7, 7), ("b", 9, 4, 3)], 5)', 'a'), ('first([("a", 8, 7, 7), ("b", 9, 9, 3)], 3)', 'b'), ('first([("a", 8, 7, 2)], 5)', 'fix data first'), ('first([("a", 6, 6, 5), ("b", 4, 9, 9)], 5)', 'a'), ('first([("a", 4, 9, 6), ("b", 6, 6, 6)], 5)', 'a')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
