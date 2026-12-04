# 1.1 Analysing results and finding bottlenecks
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


# ================================================================== task 1: Find the knee in a table
# Write knee(rows). Each row is (users, throughput), sorted by users. Return the users of the first
# row whose throughput is less than 10 percent above the row before it. Return None if throughput
# always grows by 10 percent or more.
# Why it works: This is how you spot the knee in the real table.

def knee(rows):
    for (u0, x0), (u1, x1) in zip(rows, rows[1:]):
        if x1 < x0 * 1.1:
            return u1
    return None


# ================================================================== task 2: Check a run with Little’s Law
# Write honest(users, x, r_ms, z_ms). Compute x × (r_ms + z_ms) ÷ 1000 and return True when it is
# within 10 percent of users, else False.
# Why it works: Run this after every test to catch a slow load generator.

def honest(users, x, r_ms, z_ms):
    n = x * (r_ms + z_ms) / 1000
    return abs(n - users) <= 0.1 * users


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Find the knee in a table", [('knee([(1, 10.8), (2, 21.3), (4, 39.3), (8, 39.4), (16, 39.3)])', 8), ('knee([(1, 10), (2, 20), (4, 40)])', None), ('knee([(5, 50), (10, 52)])', 10)]))
    results.append(check("Task 2: Check a run with Little’s Law", [('honest(16, 39.3, 398, 0)', True), ('honest(100, 150, 200, 0)', False), ('honest(1000, 200, 500, 4500)', True)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
