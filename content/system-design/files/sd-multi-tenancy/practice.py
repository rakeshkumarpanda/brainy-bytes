# 6.5 Multi-tenancy: many customers on one system
# Practice tasks. Fill in each function, then run this file.
# From the Brainy Bytes System Design subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data.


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


# ================================================================== task 1: Which keys mix customers?
# Write mixed(log). log is a list of triples (tenant, action, key) in order of time, where action is
# "set" or "get". A key is dangerous if a tenant reads a value that was last set by another tenant.
# A read of a key that nobody has set is harmless. Return the sorted list of dangerous keys, each
# once.
# Hint: Remember for each key who set it last.

def mixed(log):
    # your code here
    return []


# ================================================================== task 2: Fair turns with weights
# Write serve(jobs, weight, n). jobs maps a tenant to the list of its waiting jobs in order. weight
# maps a tenant to how many jobs it may have in one turn, and a missing tenant has 1. Go round the
# tenants in alphabetical order again and again. In its turn a tenant gets up to weight jobs. A
# tenant without jobs is skipped. Stop after n jobs or when none are left. Return the list of jobs
# in the order in which they are served. Do not change jobs.
# Hint: Copy the lists first. Then two loops: rounds outside, tenants inside.

def serve(jobs, weight, n):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which keys mix customers?", [('mixed([("north", "set", "total"), ("south", "get", "total")])', ['total']), ('mixed([("north", "set", "n:total"), ("south", "set", "s:total"), ("north", "get", "n:total"), ("south", "get", "s:total")])', []), ('mixed([("north", "set", "a"), ("south", "set", "a"), ("south", "get", "a")])', []), ('mixed([("north", "set", "b"), ("south", "set", "b"), ("north", "get", "b"), ("south", "get", "c"), ("x", "set", "a"), ("y", "get", "a"), ("y", "get", "a")])', ['a', 'b']), ('mixed([])', [])]))
    results.append(check("Task 2: Fair turns with weights", [('serve({"w": [1, 2, 3, 4, 5], "a": [10], "b": [20, 21]}, {}, 99)', [10, 20, 1, 21, 2, 3, 4, 5]), ('serve({"w": [1, 2, 3, 4, 5], "a": [10, 11]}, {"w": 3}, 99)', [10, 1, 2, 3, 11, 4, 5]), ('serve({"w": [1, 2, 3, 4, 5], "a": [10, 11]}, {"w": 3}, 4)', [10, 1, 2, 3]), ('serve({"a": [], "b": [7]}, {}, 5)', [7]), ('serve({}, {}, 5)', []), ('serve({"a": [1, 2]}, {}, 0)', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
