# 8.2 News feed and notifications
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


# ================================================================== task 1: A page out of sorted lists
# Write page(lists, size, before). Each list holds post numbers, the largest first. Return a pair:
# the size largest different numbers that are smaller than before, in falling order, and the
# bookmark for the next page. If before is None, begin at the top. The bookmark is the last number
# of the page, or None if nothing older is left. The same number may be in several lists and counts
# once.
# Hint: heapq.merge gives the numbers of all lists in one order. When do you know that something is
# left?

def page(lists, size, before=None):
    # your code here
    return [], None


# ================================================================== task 2: Which events may ring
# Write sounds(events, off, limit). events is a list of (second, event_id, kind) sorted by time.
# Ignore an event whose id was seen before and all kinds in the set off. The kind "order" always
# rings and does not count. Every other event rings if fewer than limit counted sounds happened in
# the last 3,600 seconds, that is, at a time greater than second - 3600. Return the list of ids that
# ring.
# Hint: Remember the times of the counted sounds and forget the old ones.

def sounds(events, off, limit):
    # your code here
    return []


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A page out of sorted lists", [('page([[98, 91, 80], [95, 90], [99, 70]], 4)', ([99, 98, 95, 91], 91)), ('page([[98, 91, 80], [95, 90], [99, 70]], 4, 91)', ([90, 80, 70], None)), ('page([[5, 4, 3], [5, 4]], 2)', ([5, 4], 4)), ('page([[5, 4], [5, 4]], 2)', ([5, 4], None)), ('page([], 3)', ([], None))]))
    results.append(check("Task 2: Which events may ring", [('sounds([(0, "a", "comment"), (5, "a", "comment"), (9, "b", "ad")], {"ad"}, 2)', ['a']), ('sounds([(0, "a", "reply"), (10, "b", "reply"), (20, "c", "order"), (30, "d", "reply")], set(), 2)', ['a', 'b', 'c']), ('sounds([(0, "a", "reply"), (3600, "b", "reply")], set(), 1)', ['a', 'b']), ('sounds([(0, "a", "reply"), (3599, "b", "reply"), (3601, "c", "reply")], set(), 1)', ['a', 'c'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
