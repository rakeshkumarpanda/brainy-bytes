# 2.3 Cryptographic failure defence: the right tools, passwords, TLS, keys and post quantum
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


# ================================================================== task 1: A TLS version checker
# Write to_disable(versions) that returns, in sorted order, every version in the list that is one of
# "SSLv3", "TLSv1.0" or "TLSv1.1".
# Why it works: Old protocol versions are one of the most common findings in TLS scans.

def to_disable(versions):
    old = {"SSLv3", "TLSv1.0", "TLSv1.1"}
    return sorted(v for v in versions if v in old)


# ================================================================== task 2: A renewal planner
# Write renew_day(lifetime, margin) that returns the day to renew a certificate: lifetime minus
# margin, but never earlier than day 1. Then write per_year(lifetime) that returns how many
# certificates a year are needed, rounded up (365 divided by lifetime).
# Why it works: Planning renewals is part of crypto hygiene now that lifetimes are shrinking.

import math

def renew_day(lifetime, margin):
    return max(1, lifetime - margin)

def per_year(lifetime):
    return math.ceil(365 / lifetime)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A TLS version checker", [('to_disable(["TLSv1.2", "TLSv1.3"])', []), ('to_disable(["TLSv1.0", "SSLv3", "TLSv1.2"])', ['SSLv3', 'TLSv1.0']), ('to_disable(["TLSv1.1"])', ['TLSv1.1'])]))
    results.append(check("Task 2: A renewal planner", [('renew_day(200, 30)', 170), ('renew_day(10, 30)', 1), ('per_year(47)', 8), ('per_year(398)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
