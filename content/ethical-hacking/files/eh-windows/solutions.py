# 1.3 Windows hardening: security baselines, patching, ASR rules, app control, BitLocker and event logging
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


# ================================================================== task 1: A baseline gap finder
# Write gaps(baseline, current). Both are dictionaries from setting name to value. Return a sorted
# list of setting names where current differs from baseline, including settings missing from
# current.
# Why it works: Policy Analyzer and compliance tools do exactly this on thousands of settings.

def gaps(baseline, current):
    return sorted(k for k, v in baseline.items() if current.get(k) != v)


# ================================================================== task 2: A Patch Tuesday calculator
# Write patch_day(year, month) that returns the day of the month (an int) of the second Tuesday.
# Why it works: Teams plan test rings around this date every month.

import datetime

def patch_day(year, month):
    d = datetime.date(year, month, 1)
    first = 1 + (1 - d.weekday()) % 7
    return first + 7


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A baseline gap finder", [('gaps({"SMB1": "Off", "LLMNR": "Off"}, {"SMB1": "On", "LLMNR": "Off"})', ['SMB1']), ('gaps({"A": 1}, {"A": 1})', []), ('gaps({"B": 1, "A": 2}, {})', ['A', 'B'])]))
    results.append(check("Task 2: A Patch Tuesday calculator", [('patch_day(2027, 1)', 12), ('patch_day(2026, 12)', 8), ('patch_day(2027, 6)', 8)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
