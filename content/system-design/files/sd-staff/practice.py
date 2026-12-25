# 8.15 Staff level design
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


# ================================================================== task 1: The longest chain
# Write programme(work). The dictionary work maps the name of a piece to a pair: its weeks and the
# list of pieces that must be finished before. The pieces can stand in any order. Return a pair: the
# week in which the programme ends, and a sorted list of all pieces that may not be late by a single
# week without moving the end. If pieces wait for each other in a circle, return (None, []).
# Hint: Go forward for the earliest end of each piece, then backward for the latest end it may have.

def programme(work):
    # your code here
    return 0, []


# ================================================================== task 2: From which month on is building cheaper
# Write wins(build, care, fee, growth, months). Building costs build at the start and care in each
# month. Renting costs fee a month in the first year. After each 12 months the fee is multiplied by
# 1 + growth / 100. Return the first month, from 1 to months, in which the sum for building is
# smaller than the sum for renting, or 0 if that does not happen. The sums are compared at the end
# of the month.
# Hint: Add month by month. Which year does a month belong to?

def wins(build, care, fee, growth, months):
    # your code here
    return 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The longest chain", [('programme({"a": (4, []), "b": (6, ["a"]), "c": (9, ["a"]), "d": (5, ["b"]), "e": (3, ["c", "d"])})', [18, ['a', 'b', 'd', 'e']]), ('programme({"end": (1, ["x", "y"]), "x": (2, []), "y": (2, [])})', [3, ['end', 'x', 'y']]), ('programme({"a": (1, ["b"]), "b": (1, ["a"])})', [None, []]), ('programme({})', [0, []])]))
    results.append(check("Task 2: From which month on is building cheaper", [('wins(120000, 2000, 7000, 0, 60)', 25), ('wins(162000, 4500, 4000, 50, 60)', 47), ('wins(162000, 4500, 4000, 0, 60)', 0), ('wins(1000, 0, 2000, 10, 12)', 1)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
