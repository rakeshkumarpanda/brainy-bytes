# 7.4 Changing data while the system runs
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


# ================================================================== task 1: One portion of a backfill
# Write portion(rows, last, size). rows is a list of dictionaries with id, name and full, sorted by
# id. full is None if the new column is empty. Take the next size rows whose id is larger than last,
# in this order, whether they are filled or not. In these rows fill full with name, but only where
# it is None. Return a tuple (number of rows that you filled, id of the last row that you looked
# at). If there are no more rows, return (0, None).
# Why it works: The third test is the trap. Both rows of the portion are already filled, so the
# number is 0, but the job is not finished. Whoever stops at zero filled rows never reaches row 9.
# The end is reached only when there are no rows after the bookmark. The last test checks that a
# value written by a customer is not covered. Note that the ids have gaps, so you must not compute
# the next range as last plus size.

def portion(rows, last, size):
    part = [row for row in rows if row["id"] > last][:size]
    if not part:
        return 0, None
    filled = 0
    for row in part:
        if row["full"] is None:
            row["full"] = row["name"]
            filled += 1
    return filled, part[-1]["id"]


# ================================================================== task 2: Find the rows that differ
# Write differing(old, new, low, high). old and new are dictionaries from id to value. Look at the
# ids from low up to but not including high. Return a tuple: the sorted list of ids at which the two
# differ (a missing row counts as None), and the number of range comparisons that you made. Compare
# the whole range first. If it is equal, you are done. If it differs and holds one id, you have
# found one. Otherwise cut at (low + high) // 2 and do the same with both halves. You may compare
# ranges directly instead of using sums.
# Why it works: Equal ranges cost one comparison, whatever their size. That is the whole gain. One
# damaged row among 1,024 costs 21, which is one for the whole and two for each of ten rounds. The
# third test shows that neighbours share most of the way. Between two real servers each comparison
# is a question that returns only a sum, so the rows themselves stay where they are.

def differing(old, new, low, high):
    if all(old.get(n) == new.get(n) for n in range(low, high)):
        return [], 1
    if high - low == 1:
        return [low], 1
    middle = (low + high) // 2
    left, a = differing(old, new, low, middle)
    right, b = differing(old, new, middle, high)
    return left + right, a + b + 1


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: One portion of a backfill", [("portion([{'id': 1, 'name': 'a', 'full': None}, {'id': 4, 'name': 'b', 'full': None}, {'id': 9, 'name': 'c', 'full': None}], 0, 2)", (2, 4)), ("portion([{'id': 1, 'name': 'a', 'full': 'A new'}, {'id': 4, 'name': 'b', 'full': None}], 0, 2)", (1, 4)), ("portion([{'id': 1, 'name': 'a', 'full': 'x'}, {'id': 4, 'name': 'b', 'full': 'y'}, {'id': 9, 'name': 'c', 'full': None}], 0, 2)", (0, 4)), ("portion([{'id': 1, 'name': 'a', 'full': None}], 1, 2)", (0, None)), ("(lambda t: (portion(t, 0, 5), t[0]['full']))([{'id': 3, 'name': 'old', 'full': 'Asha'}])", ((0, 3), 'Asha'))]))
    results.append(check("Task 2: Find the rows that differ", [("differing({1: 'a'}, {1: 'a'}, 0, 8)", ([], 1)), ("differing({1: 'a'}, {1: 'b'}, 0, 8)", ([1], 7)), ("differing({}, {5: 'x', 6: 'y'}, 0, 8)", ([5, 6], 9)), ("differing({3: 'a'}, {}, 3, 4)", ([3], 1)), ('differing({n: n for n in range(1024)}, {n: n for n in range(1024) if n != 700}, 0, 1024)', ([700], 21))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
