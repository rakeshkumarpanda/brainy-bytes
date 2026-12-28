# 5.4 Batch and stream processing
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


# ================================================================== task 1: A join with two fingers
# Both lists are sorted by key. Write merge_join(left, right). Each list holds pairs (key, value),
# and a key may occur several times in both. Return a list of (key, left value, right value) for
# every pair with the same key, in the order of the keys, then of the left list, then of the right
# list. Walk through both lists from front to back and do not build a dictionary, since in real life
# neither list fits into memory. You may keep the rows of one key.
# Hint: Move the finger with the smaller key. If both keys are equal, collect the whole group of one
# side.

def merge_join(left, right):
    # your code here
    return []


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
# Hint: Keep the newest minute of each source, the open sums and one number for the watermark. A
# window is closed when its end is not above the watermark.

def stream(events, size, slack):
    # your code here
    return [], 0


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A join with two fingers", [('merge_join([(1, "a"), (2, "b")], [(1, "x"), (3, "z")])', [(1, 'a', 'x')]), ('merge_join([(1, "a"), (1, "b")], [(1, "x"), (1, "y")])', [(1, 'a', 'x'), (1, 'a', 'y'), (1, 'b', 'x'), (1, 'b', 'y')]), ('merge_join([(2, "a")], [(1, "x"), (2, "y"), (2, "z"), (5, "q")])', [(2, 'a', 'y'), (2, 'a', 'z')]), ('merge_join([], [(1, "x")])', []), ('merge_join([(1, "a"), (3, "c"), (3, "d")], [(2, "x"), (3, "y")])', [(3, 'c', 'y'), (3, 'd', 'y')])]))
    results.append(check("Task 2: Close windows with a watermark", [('stream([("A", 1, 5), ("A", 6, 1)], 5, 0)', ([(0, 5)], 0)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7)], 5, 0)', ([(0, 5)], 7)), ('stream([("A", 1, 5), ("A", 6, 1), ("A", 2, 7), ("A", 8, 1)], 5, 3)', ([(0, 12)], 0)), ('stream([("A", 1, 1), ("A", 20, 1), ("B", 3, 1)], 5, 0)', ([], 0)), ('stream([("A", 1, 1), ("B", 2, 2), ("A", 12, 3), ("B", 11, 4), ("B", 7, 9)], 5, 0)', ([(0, 3)], 9)), ('stream([], 5, 0)', ([], 0))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
