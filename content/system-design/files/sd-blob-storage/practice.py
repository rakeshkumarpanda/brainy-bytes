# 2.4 Object and blob storage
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


# ================================================================== task 1: Plan the parts of an upload
# Write plan(size, wanted, done). All sizes are whole MB. size is the size of the file and wanted
# the part size you would like. A part has at least 5 MB, and there may be at most 10,000 parts, so
# make the part size larger if you must (whole MB, rounded up). done is a list of part numbers that
# have already arrived. Return the list of missing parts as tuples (number, start, length), with
# numbers from 1. The last part may be shorter.
# Hint: The part size is the largest of three numbers.

def plan(size, wanted, done):
    # your code here
    return []


# ================================================================== task 2: Find orphans and broken rows
# Write audit(rows, objects, now). rows is a dictionary from key to a tuple (state, time), where the
# state is waiting, ready or deleted. objects is a dictionary from key to the time at which the
# object was written. Times are in hours. Return a tuple of two sorted lists: the keys of objects
# that may be removed, and the keys of rows that must be reported. An object may be removed if its
# row is deleted, or if it has no row and is more than 24 hours old. A row must be reported if it is
# ready and has no object.
# Hint: Go through the objects first and then through the rows.

def audit(rows, objects, now):
    # your code here
    return [], []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Plan the parts of an upload", [('plan(22, 10, [])', [(1, 0, 10), (2, 10, 10), (3, 20, 2)]), ('plan(22, 10, [1, 3])', [(2, 10, 10)]), ('plan(12, 1, [])', [(1, 0, 5), (2, 5, 5), (3, 10, 2)]), ('plan(200000, 5, range(2, 10001))', [(1, 0, 20)]), ('plan(10, 5, [1, 2])', [])]))
    results.append(check("Task 2: Find orphans and broken rows", [("audit({'a': ('ready', 0), 'b': ('ready', 0)}, {'a': 1}, 50)", ([], ['b'])), ("audit({}, {'x': 10, 'y': 40}, 50)", (['x'], [])), ("audit({'d': ('deleted', 45)}, {'d': 1}, 50)", (['d'], [])), ("audit({'w': ('waiting', 49)}, {}, 50)", ([], []))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
