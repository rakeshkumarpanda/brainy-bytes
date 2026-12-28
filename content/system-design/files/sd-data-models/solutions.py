# 3.2 Choosing a data model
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


# ================================================================== task 1: The newest messages across buckets
# Write newest(partitions, channel, bucket, n). partitions is a dictionary from (channel, bucket) to
# a list of message numbers in rising order. Start with the given bucket and go back, bucket by
# bucket, down to bucket 0, until n messages are found. Return a pair: the message numbers, newest
# first, and the number of partitions that were asked. A bucket that does not exist also counts as
# asked. Stop as soon as you have n messages.
# Why it works: The third test is the quiet channel. One message was found, and four partitions were
# asked for it. This is why the size of a bucket has to suit the small channels too. A frequent
# mistake is to collect all buckets first and to cut the list at the end, which gives the right
# messages and asks every partition.

def newest(partitions, channel, bucket, n):
    found, asked = [], 0
    while bucket >= 0 and len(found) < n:
        rows = partitions.get((channel, bucket), [])
        asked += 1
        for message in reversed(rows):
            if len(found) == n:
                break
            found.append(message)
        bucket -= 1
    return found, asked


# ================================================================== task 2: A rollup that can be summed again
# Write rollup(points, seconds). points is a list of (time, value) with whole numbers. Return a
# dictionary from the start of each window to a tuple (count, low, high, total). A window starts at
# a multiple of seconds, so with seconds = 60 the time 75 belongs to the window 60. Then write
# average(windows), which returns the average of all points in such a dictionary, rounded to 2
# decimals, or None if it is empty.
# Why it works: In the second test the two windows have the averages 15 and 60. Their average would
# be 37.5, and the right answer is 30, because the first window has two points. This is the whole
# reason for storing total and count.

def rollup(points, seconds):
    windows = {}
    for time, value in points:
        start = time // seconds * seconds
        if start not in windows:
            windows[start] = (1, value, value, value)
        else:
            count, low, high, total = windows[start]
            windows[start] = (count + 1, min(low, value), max(high, value), total + value)
    return windows


def average(windows):
    if not windows:
        return None
    total = sum(w[3] for w in windows.values())
    count = sum(w[0] for w in windows.values())
    return round(total / count, 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The newest messages across buckets", [('newest({("a", 2): [21, 22], ("a", 1): [11, 12, 13]}, "a", 2, 3)', ([22, 21, 13], 2)), ('newest({("a", 2): [21, 22, 23]}, "a", 2, 2)', ([23, 22], 1)), ('newest({("a", 0): [1]}, "a", 3, 5)', ([1], 4)), ('newest({("b", 1): [5]}, "a", 1, 1)', ([], 2))]))
    results.append(check("Task 2: A rollup that can be summed again", [('rollup([(0, 10), (30, 20), (75, 60)], 60)', {0: (2, 10, 20, 30), 60: (1, 60, 60, 60)}), ('average(rollup([(0, 10), (30, 20), (75, 60)], 60))', 30.0), ('average(rollup([(5, 1), (6, 2), (7, 3), (100, 10)], 10))', 4.0), ('average({})', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
