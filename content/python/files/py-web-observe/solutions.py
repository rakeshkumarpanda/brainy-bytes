# 2.2 Observability for Python web services: logs, metrics, traces, load
# Model solutions. Try practice.py first.
# From the Brainy Bytes Python subject. Run it with: python3 <this file>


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


# ================================================================== task 1: A percentile from buckets
# Write quantile(q, limits, counts). limits are the upper limits of the buckets, growing. counts
# says how many values fell into each bucket, not added up. Find the bucket in which the value
# number q * total lies and go through it on a straight line. The first bucket begins at 0. If there
# are no values, return None. Round the result to 1 decimal.
# Why it works: For the second call the wanted value is number 9. Eight lie before the last bucket,
# so you go half of the way from 20 to 40.

def quantile(q, limits, counts):
    total = sum(counts)
    if total == 0:
        return None
    want, below, low = q * total, 0, 0
    for limit, n in zip(limits, counts):
        if n and below + n >= want:
            return round(low + (limit - low) * (want - below) / n, 1)
        below, low = below + n, limit


# ================================================================== task 2: Find the staircase in a trace
# A trace is a list of spans, each a dict with name, parent, start and end. Write staircases(spans,
# least=3). It returns a sorted list of tuples (parent, name, how many) for all spans with the same
# parent and the same name that occur at least least times and never overlap, so that each begins
# when the one before is over or later.
# Why it works: The second example has three equal calls that overlap, so they run together with
# gather and are fine. Tools for tracing find N + 1 with a rule very close to this one.

def staircases(spans, least=3):
    groups = {}
    for s in spans:
        groups.setdefault((s["parent"], s["name"]), []).append((s["start"], s["end"]))
    found = []
    for (parent, name), times in groups.items():
        times.sort()
        alone = all(a[1] <= b[0] for a, b in zip(times, times[1:]))
        if len(times) >= least and alone:
            found.append((parent, name, len(times)))
    return sorted(found)


def row(name, parent, *times):
    return [{"name": name, "parent": parent, "start": a, "end": b} for a, b in times]


# ================================================================== task 3: An alarm on the burn rate
# Write alarm(minutes, goal, limit). minutes is a list of pairs (requests, failed), one for each
# minute. For each minute look at the last 60 minutes and at the last 5, with fewer at the
# beginning. The burn rate is the share of failed requests divided by 1 - goal. Return the number of
# the first minute, counted from 1, in which both rates are above limit, or None. A window without
# requests has the rate 0.
# Why it works: The long window makes sure that it matters, the short one that it is still
# happening. The first example rings after 22 bad minutes, the second in the first.

def alarm(minutes, goal, limit):
    def rate(part):
        total = sum(n for n, _ in part)
        failed = sum(f for _, f in part)
        return failed / total / (1 - goal) if total else 0

    for now in range(1, len(minutes) + 1):
        long = minutes[max(0, now - 60):now]
        short = minutes[max(0, now - 5):now]
        if rate(long) > limit and rate(short) > limit:
            return now
    return None


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A percentile from buckets", [('quantile(0.5, [10, 20, 40], [2, 6, 2])', 15.0), ('quantile(0.9, [10, 20, 40], [2, 6, 2])', 30.0), ('quantile(0.5, [100], [4])', 50.0), ('quantile(0.99, [1, 2], [0, 0])', None)]))
    results.append(check("Task 2: Find the staircase in a trace", [('staircases(row("SELECT book", "GET /authors", (0, 2), (2, 4), (5, 7)))', [('GET /authors', 'SELECT book', 3)]), ('staircases(row("GET price", "GET /cart", (0, 9), (0, 8), (1, 9)))', []), ('staircases(row("SELECT a", "x", (4, 5), (0, 1), (2, 3)) + row("SELECT b", "x", (0, 1), (1, 2)))', [('x', 'SELECT a', 3)]), ('staircases(row("SELECT a", "x", (0, 1), (1, 2)) + row("SELECT a", "y", (2, 3)))', [])]))
    results.append(check("Task 3: An alarm on the burn rate", [('alarm([(100, 0)] * 60 + [(100, 4)] * 60, 0.999, 14.4)', 82), ('alarm([(100, 0)] * 60 + [(100, 100)] * 5, 0.999, 14.4)', 61), ('alarm([(100, 0)] * 100 + [(100, 8)] + [(100, 0)] * 50, 0.999, 14.4)', None), ('alarm([(0, 0)] * 10, 0.99, 1)', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
