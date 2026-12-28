# 3.2 Choosing a data model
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


# ================================================================== task 1: The newest messages across buckets
# Write newest(partitions, channel, bucket, n). partitions is a dictionary from (channel, bucket) to
# a list of message numbers in rising order. Start with the given bucket and go back, bucket by
# bucket, down to bucket 0, until n messages are found. Return a pair: the message numbers, newest
# first, and the number of partitions that were asked. A bucket that does not exist also counts as
# asked. Stop as soon as you have n messages.
# Hint: Walk backwards through the bucket numbers, and backwards through each list.

def newest(partitions, channel, bucket, n):
    # your code here
    return [], 0


# ================================================================== task 2: A rollup that can be summed again
# Write rollup(points, seconds). points is a list of (time, value) with whole numbers. Return a
# dictionary from the start of each window to a tuple (count, low, high, total). A window starts at
# a multiple of seconds, so with seconds = 60 the time 75 belongs to the window 60. Then write
# average(windows), which returns the average of all points in such a dictionary, rounded to 2
# decimals, or None if it is empty.
# Hint: Whole number division gives the start of the window.

def rollup(points, seconds):
    # your code here
    return {}


def average(windows):
    # your code here
    return None


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The newest messages across buckets", [('newest({("a", 2): [21, 22], ("a", 1): [11, 12, 13]}, "a", 2, 3)', ([22, 21, 13], 2)), ('newest({("a", 2): [21, 22, 23]}, "a", 2, 2)', ([23, 22], 1)), ('newest({("a", 0): [1]}, "a", 3, 5)', ([1], 4)), ('newest({("b", 1): [5]}, "a", 1, 1)', ([], 2))]))
    results.append(check("Task 2: A rollup that can be summed again", [('rollup([(0, 10), (30, 20), (75, 60)], 60)', {0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}), ('average(rollup([(0, 10), (30, 20), (75, 60)], 60))', 30.0), ('average(rollup([(5, 1), (6, 2), (7, 3), (100, 10)], 10))', 4.0), ('average({})', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
