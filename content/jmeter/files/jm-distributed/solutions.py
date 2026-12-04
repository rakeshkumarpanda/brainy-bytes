# 2.1 Distributed testing
# Model solutions. Try practice.py first.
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


# ================================================================== task 1: Threads per server
# Write plan(goal, servers). Return a pair: threads per server, rounded up, and the real total users
# that gives.
# Why it works: Pass the first number as -Gusers.

def plan(goal, servers):
    per = -(-goal // servers)
    return per, per * servers


# ================================================================== task 2: Join results files
# Write join(files). files is a list of lists of CSV lines, each starting with the same header.
# Return one list with the header once, then every data line in order.
# Why it works: Then build one report with jmeter -g.

def join(files):
    out = files[0][:1]
    for f in files:
        out += f[1:]
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Threads per server", [('plan(600, 3)', (200, 600)), ('plan(1000, 3)', (334, 1002))]))
    results.append(check("Task 2: Join results files", [('join([["h", "a"], ["h", "b", "c"]])', ['h', 'a', 'b', 'c']), ('join([["h"]])', ['h'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
