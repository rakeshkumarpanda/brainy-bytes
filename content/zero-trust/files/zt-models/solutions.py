# 2.1 Zero trust models: the CISA maturity model, NIST builds and the DoD strategy
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Name the stage
# Write stage(n) that returns the CISA stage name for 0, 1, 2 or 3, and "unknown" for anything else.
# Why it works: Turning scores into names makes reports readable.

def stage(n):
    names = ["Traditional", "Initial", "Advanced", "Optimal"]
    return names[n] if 0 <= n < len(names) else "unknown"


# ================================================================== task 2: Find the weakest pillars
# Write weakest(scores). scores maps pillar names to numbers. Return a sorted list of every pillar
# with the lowest score. Return an empty list for an empty dict.
# Why it works: Ties matter: two weak pillars may need work in the same quarter.

def weakest(scores):
    if not scores:
        return []
    low = min(scores.values())
    return sorted(p for p, v in scores.items() if v == low)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Name the stage", [('stage(0)', 'Traditional'), ('stage(1)', 'Initial'), ('stage(2)', 'Advanced'), ('stage(3)', 'Optimal'), ('stage(9)', 'unknown')]))
    results.append(check("Task 2: Find the weakest pillars", [('weakest({"Identity": 2, "Data": 0, "Devices": 0})', ['Data', 'Devices']), ('weakest({"Identity": 1})', ['Identity']), ('weakest({})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
