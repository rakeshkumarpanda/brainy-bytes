# 5.4 Batch and stream processing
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


# ================================================================== task 1: A join with two fingers
# Both lists are sorted by key. Write merge_join(left, right). Each list holds pairs (key, value),
# and a key may occur several times in both. Return a list of (key, left value, right value) for
# every pair with the same key, in the order of the keys, then of the left list, then of the right
# list. Walk through both lists from front to back and do not build a dictionary, since in real life
# neither list fits into memory. You may keep the rows of one key.
# Why it works: Each finger moves only forward, so the join costs one walk through each list. The
# group of one key must be kept, because every row of the other side needs all of it. This is why a
# heavy key hurts here as well: its group has to fit into memory. The usual mistake is to move both
# fingers after a match, and then the second test returns two rows in place of four.

def merge_join(left, right):
    result, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        a, b = left[i][0], right[j][0]
        if a < b:
            i += 1
        elif a > b:
            j += 1
        else:
            group = []
            while j < len(right) and right[j][0] == a:
                group.append(right[j][1])
                j += 1
            while i < len(left) and left[i][0] == a:
                result += [(a, left[i][1], value) for value in group]
                i += 1
    return result


# ================================================================== task 2: Close windows with a watermark
# Write stream(events, size, slack). events is a list of (source, minute, amount) in the order of
# arrival. All sources that appear in the list are known from the beginning. As long as one of them
# has sent nothing, there is no watermark. Otherwise it is the smallest of the newest minutes of all
# sources, minus slack, and it never goes back. For each event, first check whether its window is
# closed. If it is, add its amount to the dropped sum. If not, add it to the window. Then move the
# watermark and close every window whose end is less than or equal to it, the earliest first. Return
# a pair: the list of (start, sum) of the closed windows in the order in which they were closed, and
# the dropped sum. Windows without events are not reported, and a late event for a window whose end
# has been passed is dropped even if that window was empty.
# Why it works: The third test is the second one with a slack of 3. The late event finds its window
# open, and the result comes one event later. In the fourth test source A is far ahead, and nothing
# is closed, since B has only reached minute 3. In the fifth the event of minute 7 is dropped
# although its window from 5 never had an event. The watermark had passed 10, so the window counted
# as finished and empty. A common mistake is to remember only windows that were closed with a
# result. Then this event would open the window again.

def stream(events, size, slack):
    newest = {source: None for source, _, _ in events}
    sums, closed, dropped, mark = {}, [], 0, None
    for source, minute, amount in events:
        start = minute - minute % size
        if mark is not None and start + size <= mark:
            dropped += amount
        else:
            sums[start] = sums.get(start, 0) + amount
        newest[source] = minute if newest[source] is None else max(newest[source], minute)
        if None in newest.values():
            continue
        now = min(newest.values()) - slack
        mark = now if mark is None else max(mark, now)
        for start in sorted(sums):
            if start + size <= mark:
                closed.append((start, sums.pop(start)))
    return closed, dropped


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A join with two fingers", [('merge_join([(1, "a"), (2, "b")], [(1, "x"), (3, "z")])', [(1, 'a', 'x')]), ('merge_join([(1, "a"), (1, "b")], [(1, "x"), (1, "y")])', [(1, 'a', 'x'), (1, 'a', 'y'), (1, 'b', 'x'), (1, 'b', 'y')]), ('merge_join([(2, "a")], [(1, "x"), (2, "y"), (2, "z"), (5, "q")])', [(2, 'a', 'y'), (2, 'a', 'z')]), ('merge_join([], [(1, "x")])', []), ('merge_join([(1, "a"), (3, "c"), (3, "d")], [(2, "x"), (3, "y")])', [(3, 'c', 'y'), (3, 'd', 'y')])]))
    results.append(check("Task 2: Close windows with a watermark", [('stream([("A", 1, 5), ("A", 6, 1)], 5, 0)', ([(0, 5)], 0)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7)], 5, 0)', ([(0, 5)], 7)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7), ("A", 8, 1)], 5, 3)', ([(0, 12)], 0)), ('stream([("A", 1, 1), ("A", 20, 1), ("B", 3, 1)], 5, 0)', ([], 0)), ('stream([("A", 1, 1), ("B", 2, 2), ("A", 12, 3), ("B", 11, 4), ("B", 7, 9)], 5, 0)', ([(0, 3)], 9)), ('stream([], 5, 0)', ([], 0))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
