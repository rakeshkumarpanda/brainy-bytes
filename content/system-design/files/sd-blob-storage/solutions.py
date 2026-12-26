# 2.4 Object and blob storage
# Model solutions. Try practice.py first.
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
# Why it works: The fourth test has a file of 200 GB. With parts of 5 MB it would need 40,000 parts,
# so the size grows to 20 MB. The list of finished parts makes the same function useful for the
# first start and for going on after a break. One warning: the part size must stay the same when you
# continue, or the numbers mean other pieces of the file. So store it together with the upload.

def plan(size, wanted, done):
    part = max(wanted, 5, -(-size // 10000))
    have = set(done)
    out = []
    number, start = 1, 0
    while start < size:
        if number not in have:
            out.append((number, start, min(part, size - start)))
        number += 1
        start += part
    return out


# ================================================================== task 2: Find orphans and broken rows
# Write audit(rows, objects, now). rows is a dictionary from key to a tuple (state, time), where the
# state is waiting, ready or deleted. objects is a dictionary from key to the time at which the
# object was written. Times are in hours. Return a tuple of two sorted lists: the keys of objects
# that may be removed, and the keys of rows that must be reported. An object may be removed if its
# row is deleted, or if it has no row and is more than 24 hours old. A row must be reported if it is
# ready and has no object.
# Why it works: The 24 hours are the important detail. An object without a row may be brand new,
# with its row about to be written or not yet visible to your reader. If the cleaner removed it at
# once, it would destroy healthy uploads. A cleaner that deletes needs a waiting time that is much
# longer than any normal process. In real life let it only report for the first weeks, and read its
# lists before you let it delete.

def audit(rows, objects, now):
    remove = []
    for key, written in objects.items():
        if key in rows:
            if rows[key][0] == "deleted":
                remove.append(key)
        elif now - written > 24:
            remove.append(key)
    report = [key for key, (state, _) in rows.items() if state == "ready" and key not in objects]
    return sorted(remove), sorted(report)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Plan the parts of an upload", [('plan(22, 10, [])', [(1, 0, 10), (2, 10, 10), (3, 20, 2)]), ('plan(22, 10, [1, 3])', [(2, 10, 10)]), ('plan(12, 1, [])', [(1, 0, 5), (2, 5, 5), (3, 10, 2)]), ('plan(200000, 5, range(2, 10001))', [(1, 0, 20)]), ('plan(10, 5, [1, 2])', [])]))
    results.append(check("Task 2: Find orphans and broken rows", [("audit({'a': ('ready', 0), 'b': ('ready', 0)}, {'a': 1}, 50)", ([], ['b'])), ("audit({}, {'x': 10, 'y': 40}, 50)", (['x'], [])), ("audit({'d': ('deleted', 45)}, {'d': 1}, 50)", (['d'], [])), ("audit({'w': ('waiting', 49)}, {}, 50)", ([], []))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
