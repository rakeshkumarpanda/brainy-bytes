# 3.3 Logs, LSM trees and B-trees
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


# ================================================================== task 1: Merge sorted files
# Write merge_files(files, last). files is a list of sorted lists of (key, value), newest file
# first. A value of None is a tombstone. Return one sorted list in which each key appears once, with
# its newest value. If last is True, no older files exist below these, so tombstones are dropped. If
# it is False, tombstones must stay in the result.
# Why it works: The third test is the important one. If a tombstone is dropped too early while an
# even older file still contains the key, the deleted value comes back from the dead. In Cassandra,
# where copies on other machines may have missed the deletion, tombstones are kept for ten days by
# default for the same reason. A real engine would walk through all files at once and not load them
# into a dictionary, since they can be larger than the memory.

def merge_files(files, last):
    newest = {}
    for file in reversed(files):
        for key, value in file:
            newest[key] = value
    return sorted((k, v) for k, v in newest.items() if not (last and v is None))


# ================================================================== task 2: Recovery from the log
# Write recover(disk, log). disk is a dictionary from page to value, as it was found after the
# crash. log is a list of entries: ("set", tx, page, value) or ("commit", tx). The last entry may be
# damaged, and then it is None: everything from the first None on is ignored. Return a new
# dictionary in which all changes of committed transactions are carried out, in the order of the
# log. Do not change the given dictionary.
# Why it works: In the second test page a was already on the disk, and the change is simply
# repeated. This is allowed because the log stores the new value and not the difference. If it said
# take one away, a second recovery would take away one more. The fifth test shows why nothing after
# a damaged entry may be trusted: the damage means that the writing stopped there.

def recover(disk, log):
    if None in log:
        log = log[:log.index(None)]
    done = {entry[1] for entry in log if entry[0] == "commit"}
    pages = dict(disk)
    for entry in log:
        if entry[0] == "set" and entry[1] in done:
            pages[entry[2]] = entry[3]
    return pages


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Merge sorted files", [('merge_files([[(1, "new"), (3, "c")], [(1, "old"), (2, "b")]], True)', [(1, 'new'), (2, 'b'), (3, 'c')]), ('merge_files([[(2, None)], [(1, "a"), (2, "b")]], True)', [(1, 'a')]), ('merge_files([[(2, None)], [(1, "a"), (2, "b")]], False)', [(1, 'a'), (2, None)]), ('merge_files([[(5, "z")], [(5, None)], [(5, "y")]], True)', [(5, 'z')]), ('merge_files([], True)', [])]))
    results.append(check("Task 2: Recovery from the log", [('recover({"a": 5, "b": 3}, [("set", 1, "a", 4), ("set", 1, "b", 4), ("commit", 1)])', {'a': 4, 'b': 4}), ('recover({"a": 4, "b": 3}, [("set", 1, "a", 4), ("set", 1, "b", 4), ("commit", 1), ("set", 2, "a", 1)])', {'a': 4, 'b': 4}), ('recover({"a": 5}, [("set", 1, "a", 4), None])', {'a': 5}), ('recover({"a": 0}, [("set", 1, "a", 7), ("set", 2, "a", 9), ("commit", 2), ("commit", 1)])', {'a': 9}), ('recover({"a": 5}, [("set", 1, "a", 4), None, ("commit", 1)])', {'a': 5})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
