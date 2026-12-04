# 1.1 Command line runs (CLI mode)
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes Performance Testing with JMeter subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up or recorded test results.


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


# ================================================================== task 1: Read a summary line
# Write parse(line) for a JMeter summary line. Return a dictionary with samples (int), rate (float),
# avg (int) and err_pct (float).
# Hint: One regex with four groups.

import re

def parse(line):
    # your code here
    pass


# ================================================================== task 2: Build the command
# Write command(plan, users, report). Return the text jmeter -n -t PLAN -l results.jtl
# -Jusers=USERS, and when report is True add -f -e -o report at the end.
# Hint: Join the parts.

def command(plan, users, report):
    # your code here
    pass


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Read a summary line", [('parse("summary =    169 in 00:00:12 =   14.2/s Avg:    22 Min:    21 Max:    52 Err:     0 (0.00%)")', {'samples': 169, 'rate': 14.2, 'avg': 22, 'err_pct': 0.0}), ('parse("summary +     10 in 00:00:05 =    2.0/s Avg:   100 Min:    90 Max:   140 Err:     1 (10.00%) Active: 2 Started: 2 Finished: 0")', {'samples': 10, 'rate': 2.0, 'avg': 100, 'err_pct': 10.0})]))
    results.append(check("Task 2: Build the command", [('command("shop.jmx", 50, False)', 'jmeter -n -t shop.jmx -l results.jtl -Jusers=50'), ('command("a.jmx", 5, True)', 'jmeter -n -t a.jmx -l results.jtl -Jusers=5 -f -e -o report')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
