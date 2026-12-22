# 6.6 FDE interviews and the decomposition round
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Collect every item from linked pages
# Write collect(pages). pages is a dictionary from a cursor to a page, and each page is {"items":
# [...], "next": cursor or None}. Start at cursor "0", follow next until it is None, and return
# every item once, in the order first seen.
# Why it works: The same loop, with retries and a page limit added, is the classic FDE coding
# screen.

def collect(pages):
    out, seen, cursor = [], set(), "0"
    while cursor is not None:
        page = pages[cursor]
        for item in page["items"]:
            if item not in seen:
                seen.add(item)
                out.append(item)
        cursor = page["next"]
    return out


# ================================================================== task 2: Fix the double count
# The starter code counts a visitor twice when the same person appears in two sources on the same
# day. Fix unique_daily(sources) so it returns a dictionary from day to the number of different
# users seen that day across all sources. Each source is a list of (user, day) pairs.
# Why it works: Moving one line fixes it. That is what the re-engineering round rewards: find the
# one wrong line, prove it with a test, change only that.

def unique_daily(sources):
    counts, seen = {}, set()
    for source in sources:
        for user, day in source:
            if (user, day) not in seen:
                seen.add((user, day))
                counts[day] = counts.get(day, 0) + 1
    return counts


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Collect every item from linked pages", [('collect({"0": {"items": [1, 2], "next": "a"}, "a": {"items": [2, 3], "next": None}})', [1, 2, 3]), ('collect({"0": {"items": [], "next": None}})', []), ('collect({"0": {"items": [5], "next": "x"}, "x": {"items": [6, 7], "next": "y"}, "y": {"items": [7, 8], "next": None}})', [5, 6, 7, 8])]))
    results.append(check("Task 2: Fix the double count", [('unique_daily([[("ana", "d1"), ("ben", "d1")], [("ana", "d1"), ("cy", "d2")]])', {'d1': 2, 'd2': 1}), ('unique_daily([])', {}), ('unique_daily([[("ana", "d1"), ("ana", "d1")]])', {'d1': 1}), ('unique_daily([[("a", "d1")], [("a", "d2")], [("a", "d1")]])', {'d1': 1, 'd2': 1})]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
