# 8.10 Design ad click counting, top lists, metrics and leaderboards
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


# ================================================================== task 1: Sums with late and repeated clicks
# Write sums(clicks, wait). clicks is a list of (id, happened, arrived) in seconds, in the order of
# arrival. A click belongs to the minute happened // 60. A minute m is open as long as arrived is at
# most (m + 1) × 60 + wait. Count each id only once, at its first arrival. Return the pair (live,
# late). live is a dictionary from minute to the clicks that came in time. late is a dictionary with
# the clicks that came after the closing.
# Why it works: The third test is a click that comes late and twice. The id must be remembered for
# late clicks too, or the correction of the night would charge for it twice. A real job cannot keep
# all ids for ever. It keeps those of the last hour, and the nightly count sees the whole day.

def sums(clicks, wait):
    live, late, seen = {}, {}, set()
    for name, happened, arrived in clicks:
        if name in seen:
            continue
        seen.add(name)
        minute = happened // 60
        box = live if arrived <= (minute + 1) * 60 + wait else late
        box[minute] = box.get(minute, 0) + 1
    return (live, late)


# ================================================================== task 2: Join what many servers report
# Write join(parts). Each part is the report of one server: {"count": c, "sum": s, "max": m,
# "boxes": [..]}. The boxes say how many answers took at most 10, 50, 100, 500 and 1000 ms, so each
# box contains the smaller ones too, and the last one equals count. Return a tuple (average,
# largest, p95). The average is rounded to one decimal. p95 is the border of the first box that
# holds at least 95 percent of all answers. At least one part has a count above 0.
# Why it works: In the first test 900 of 1,000 answers are within 100 ms, which is only 90 percent,
# so the answer is the next border, 500. The average of the two averages would be 140 and not 60.
# The third test contains a server without any answer. Whoever calculates an average for each server
# first divides by zero there.

def join(parts):
    edges = [10, 50, 100, 500, 1000]
    count = sum(p["count"] for p in parts)
    total = sum(p["sum"] for p in parts)
    boxes = [sum(p["boxes"][i] for p in parts) for i in range(5)]
    p95 = next(e for e, n in zip(edges, boxes) if n * 100 >= 95 * count)
    return (round(total / count, 1), max(p["max"] for p in parts), p95)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Sums with late and repeated clicks", [('sums([("a", 5, 7), ("b", 50, 66), ("b", 50, 68), ("c", 62, 63), ("d", 58, 95)], 10)', ({0: 2, 1: 1}, {0: 1})), ('sums([("a", 59, 70), ("b", 59, 71)], 10)', ({0: 1}, {0: 1})), ('sums([("a", 1, 200), ("a", 1, 201)], 0)', ({}, {0: 1})), ('sums([], 10)', ({}, {}))]))
    results.append(check("Task 2: Join what many servers report", [('join([{"count": 900, "sum": 36000, "max": 90, "boxes": [0, 800, 900, 900, 900]}, {"count": 100, "sum": 24000, "max": 700, "boxes": [0, 0, 0, 90, 100]}])', (60.0, 700, 500)), ('join([{"count": 10, "sum": 50, "max": 9, "boxes": [10, 10, 10, 10, 10]}])', (5.0, 9, 10)), ('join([{"count": 0, "sum": 0, "max": 0, "boxes": [0, 0, 0, 0, 0]}, {"count": 4, "sum": 1000, "max": 400, "boxes": [0, 1, 2, 4, 4]}])', (250.0, 400, 500))]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
