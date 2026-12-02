# 1.2 Red, Blue, Purple and White teams in real time
# Practice tasks. Fill in each function, then run this file.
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


# ================================================================== task 1: Mean time to detect
# Write mttd(pairs). pairs is a list of (started, detected) times in minutes. Return the average of
# detected minus started, or 0 for an empty list.
# Hint: Subtract inside a sum, then divide by the length.

def mttd(pairs):
    # your code here
    pass


# ================================================================== task 2: A triage queue
# Write order(alerts, value). alerts is a list of (id, severity, asset) and value maps an asset to
# its criticality (default 1 if missing). Return the ids sorted by severity × criticality, highest
# first, keeping the original order for ties.
# Hint: Python’s sorted is stable, so ties keep their order. Sort by the negative score.

def order(alerts, value):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Mean time to detect", [('mttd([(0, 30), (10, 70)])', 45.0), ('mttd([])', 0), ('mttd([(5, 5)])', 0.0)]))
    results.append(check("Task 2: A triage queue", [('order([("a", 2, "pc"), ("b", 4, "dc")], {"dc": 5, "pc": 1})', ['b', 'a']), ('order([("a", 3, "x"), ("b", 3, "y")], {})', ['a', 'b']), ('order([], {})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
