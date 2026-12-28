# 8.2 News feed and notifications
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


# ================================================================== task 1: A page out of sorted lists
# Write page(lists, size, before). Each list holds post numbers, the largest first. Return a pair:
# the size largest different numbers that are smaller than before, in falling order, and the
# bookmark for the next page. If before is None, begin at the top. The bookmark is the last number
# of the page, or None if nothing older is left. The same number may be in several lists and counts
# once.
# Why it works: The loop goes one number further than the page, and this is how it learns whether
# anything older exists. If you return the last number always, the phone asks for one more, empty
# page. The fourth test checks the double at the very end: the second 4 is not something new, so
# there is no next page. In a real system you would begin each list at the bookmark instead of
# skipping, which the sorted set does with one look.

import heapq

def page(lists, size, before=None):
    out = []
    for n in heapq.merge(*lists, reverse=True):
        if before is not None and n >= before:
            continue
        if out and n == out[-1]:
            continue
        if len(out) == size:
            return out, out[-1]
        out.append(n)
    return out, None


# ================================================================== task 2: Which events may ring
# Write sounds(events, off, limit). events is a list of (second, event_id, kind) sorted by time.
# Ignore an event whose id was seen before and all kinds in the set off. The kind "order" always
# rings and does not count. Every other event rings if fewer than limit counted sounds happened in
# the last 3,600 seconds, that is, at a time greater than second - 3600. Return the list of ids that
# ring.
# Why it works: The last test shows the finest point. The event at 3599 did not ring, so it must not
# be counted, and at 3601 the sound from second 0 is more than an hour old. If you count every event
# and not every sound, a busy evening keeps the phone silent for ever. The orders are left out of
# the count, since otherwise two parcels would swallow the reply of a friend.

def sounds(events, off, limit):
    seen, counted, out = set(), [], []
    for second, event_id, kind in events:
        if event_id in seen or kind in off:
            continue
        seen.add(event_id)
        if kind == "order":
            out.append(event_id)
            continue
        counted = [s for s in counted if s > second - 3600]
        if len(counted) < limit:
            counted.append(second)
            out.append(event_id)
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A page out of sorted lists", [('page([[98, 91, 80], [95, 90], [99, 70]], 4)', ([99, 98, 95, 91], 91)), ('page([[98, 91, 80], [95, 90], [99, 70]], 4, 91)', ([90, 80, 70], None)), ('page([[5, 4, 3], [5, 4]], 2)', ([5, 4], 4)), ('page([[5, 4], [5, 4]], 2)', ([5, 4], None)), ('page([], 3)', ([], None))]))
    results.append(check("Task 2: Which events may ring", [('sounds([(0, "a", "comment"), (5, "a", "comment"), (9, "b", "ad")], {"ad"}, 2)', ['a']), ('sounds([(0, "a", "reply"), (10, "b", "reply"), (20, "c", "order"), (30, "d", "reply")], set(), 2)', ['a', 'b', 'c']), ('sounds([(0, "a", "reply"), (3600, "b", "reply")], set(), 1)', ['a', 'b']), ('sounds([(0, "a", "reply"), (3599, "b", "reply"), (3601, "c", "reply")], set(), 1)', ['a', 'c'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
