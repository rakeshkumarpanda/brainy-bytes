# 6.2 Adoption and change management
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


# ================================================================== task 1: Adoption rate
# Write adoption(done, eligible) that returns the percent of eligible people who finished a task,
# rounded to 1 decimal place. Return 0.0 when eligible is 0.
# Why it works: The same number, every week, is what makes a trend the sponsor trusts.

def adoption(done, eligible):
    if eligible == 0:
        return 0.0
    return round(done / eligible * 100, 1)


# ================================================================== task 2: This week’s fixes
# Write fixes(items, days). Each item is a tuple (name, users, minutes, times, fix_days). Hours lost
# = users × minutes × times / 60. Sort items by hours lost divided by fix_days, highest first (keep
# the input order for ties). Go down the list and choose each item whose fix_days still fit in the
# remaining days. Return the list of chosen names in the order chosen.
# Why it works: A short, priced list each week keeps the loop honest and fast.

def fixes(items, days):
    ranked = sorted(items, key=lambda it: it[1] * it[2] * it[3] / 60 / it[4], reverse=True)
    chosen, used = [], 0
    for name, users, minutes, times, fix_days in ranked:
        if used + fix_days <= days:
            chosen.append(name)
            used += fix_days
    return chosen


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Adoption rate", [('adoption(90, 400)', 22.5), ('adoption(1, 3)', 33.3), ('adoption(0, 0)', 0.0), ('adoption(50, 50)', 100.0)]))
    results.append(check("Task 2: This week’s fixes", [('fixes([("a", 80, 1, 10, 1), ("b", 120, 1, 15, 4), ("c", 200, 1, 4, 1)], 3)', ['a', 'c']), ('fixes([("a", 80, 1, 10, 1), ("b", 120, 1, 15, 4), ("c", 200, 1, 4, 1)], 6)', ['a', 'c', 'b']), ('fixes([("big", 10, 10, 10, 5)], 2)', []), ('fixes([("x", 60, 1, 1, 1), ("y", 60, 2, 1, 2)], 3)', ['x', 'y'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
