# 3.6 Partitioning and sharding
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


# ================================================================== task 1: A hash ring with weights
# The function place(text) is given and returns a number from 0 to 999. Write build(weights). It
# gets a dictionary from machine to number of places and returns the sorted list of pairs
# (place(f"{machine}-{i}"), machine) for i from 0. Then write owners(ring, key, copies), which
# returns the list of the first copies different machines, clockwise from place(key). A machine
# exactly at the place of the key counts. If there are fewer machines than copies, return all of
# them.
# Hint: bisect_left finds the first place that is not smaller than the key. The remainder jumps over
# the top.

import zlib


def place(text):
    return zlib.crc32(text.encode()) % 1000


def build(weights):
    # your code here
    return []


def owners(ring, key, copies):
    # your code here
    return []


# ================================================================== task 2: Move as few boxes as possible
# A table says which boxes each machine has, for example {"a": [0, 1, 2, 3], "b": [4, 5]}. Write
# plan(table, machines), where machines is the list of machines after the change. It returns a list
# of moves (box, from, to), so that afterwards the numbers of boxes differ by at most one and as few
# boxes as possible move. Machines that are not in machines must give away everything. Rule for the
# order: the target sizes are the average rounded down, and the remaining boxes go one each to the
# machines that have the most boxes now (at a tie the one that comes first in machines). A machine
# gives away its boxes from the end of its list. Go through the old machines in the order of the
# table, and fill the receivers in the order of machines.
# Hint: First decide how many boxes each machine should have at the end. Then it is clear who gives
# and who takes.

def plan(table, machines):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A hash ring with weights", [('len(build({"a": 3, "b": 5}))', 8), ('build({"a": 2, "b": 1}) == sorted(build({"a": 2, "b": 1}))', True), ('owners([(100, "a"), (400, "b"), (900, "c")], "x", 1) == [("a" if place("x") <= 100 or place("x") > 900 else "b" if place("x") <= 400 else "c")]', True), ('sorted(owners(build({"a": 4, "b": 4, "c": 4}), "user", 3))', ['a', 'b', 'c']), ('sorted(owners(build({"a": 4, "b": 4}), "user", 3))', ['a', 'b']), ('owners([(place("k"), "here"), (999, "last")], "k", 1)', ['here'])]))
    results.append(check("Task 2: Move as few boxes as possible", [('plan({"a": [0, 1, 2], "b": [3, 4, 5]}, ["a", "b", "c"])', [(2, 'a', 'c'), (5, 'b', 'c')]), ('plan({"a": [0, 1], "b": [2, 3]}, ["a", "b"])', []), ('plan({"a": [0, 1], "b": [2, 3], "c": [4, 5]}, ["a", "b"])', [(5, 'c', 'a'), (4, 'c', 'b')]), ('plan({"a": [0, 1, 2, 3, 4], "b": []}, ["a", "b"])', [(4, 'a', 'b'), (3, 'a', 'b')]), ('len(plan({m: list(range(i * 15, i * 15 + 15)) for i, m in enumerate("abcdefgh")}, list("abcdefghijkl")))', 40)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
