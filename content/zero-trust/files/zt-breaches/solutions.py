# 1.2 Lessons from real identity breaches: six cases and the fixes that repeat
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


# ================================================================== task 1: Map a way in to a fix
# Write fix(way_in). Return "MFA" if way_in contains "no MFA", "passkeys" if it contains "push",
# "caller checks" if it contains "help desk", else "review".
# Why it works: Order matters: "MFA push" contains MFA but not "no MFA".

def fix(way_in):
    if "no MFA" in way_in:
        return "MFA"
    if "push" in way_in:
        return "passkeys"
    if "help desk" in way_in:
        return "caller checks"
    return "review"


# ================================================================== task 2: Days inside
# Write days_inside(entry, damage). Both are strings like "2024-02-12". Return the number of days
# between them.
# Why it works: 2024 is a leap year, so 28 February to 1 March is 2 days.

from datetime import date

def days_inside(entry, damage):
    return (date.fromisoformat(damage) - date.fromisoformat(entry)).days


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Map a way in to a fix", [('fix("portal with no MFA")', 'MFA'), ('fix("MFA push fatigue")', 'passkeys'), ('fix("help desk reset")', 'caller checks'), ('fix("forged token")', 'review')]))
    results.append(check("Task 2: Days inside", [('days_inside("2024-02-12", "2024-02-21")', 9), ('days_inside("2024-01-01", "2024-01-01")', 0), ('days_inside("2024-02-28", "2024-03-01")', 2)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
