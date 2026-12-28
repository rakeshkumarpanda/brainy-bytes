# 7.1 Observability: seeing inside a running system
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


# ================================================================== task 1: The critical path of a trace
# Write self_times(spans). spans is a list of tuples (id, parent, start, end) with whole numbers in
# ms. The children of one span never overlap and lie inside their parent. Return a dictionary that
# gives for each id the time that the span worked itself, which is its duration without the
# durations of its direct children.
# Why it works: The third test is the tree of the program in the lesson on trace context. Payment
# worked 160 ms itself, while the gateway and orders worked only 30 each although their bars are the
# longest. Long bars at the top of a trace prove nothing. The time that a span spent itself does.
# The loop runs twice, so it does not matter in which order the spans arrive, which is important,
# since children report before their parents.

def self_times(spans):
    own = {}
    for sid, parent, start, end in spans:
        own[sid] = end - start
    for sid, parent, start, end in spans:
        if parent is not None:
            own[parent] -= end - start
    return own


# ================================================================== task 2: A percentile from buckets
# Write quantile(q, bounds, counts). q lies between 0 and 1. bounds are the upper limits of the
# buckets in rising order, the first bucket begins at 0. counts[i] is the number of values that are
# at most bounds[i], so the counts never fall. Find the first bucket whose count is at least q ×
# total and return the value inside it, assuming an even spread, rounded to one decimal. Return None
# if there are no values.
# Why it works: The first test gives the 700 of the lesson, while the true value was 900. The second
# one lies exactly on a limit, and there a histogram is exact. That is the reason for placing a
# limit at the value you have promised. A common mistake is to return the upper limit of the bucket.
# It is on the safe side, and it makes the line jump whenever one more request crosses a limit.

def quantile(q, bounds, counts):
    total = counts[-1]
    if total == 0:
        return None
    rank = q * total
    for i, n in enumerate(counts):
        if n >= rank and n > 0:
            low = bounds[i - 1] if i else 0
            below = counts[i - 1] if i else 0
            return round(low + (bounds[i] - low) * (rank - below) / (n - below), 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: The critical path of a trace", [("self_times([('a', None, 0, 100)])", {'a': 100}), ("self_times([('a', None, 0, 100), ('b', 'a', 20, 80)])", {'a': 40, 'b': 60}), ("self_times([('g', None, 0, 260), ('o', 'g', 20, 250), ('s', 'o', 50, 90), ('p', 'o', 90, 250)])", {'g': 30, 'o': 30, 's': 40, 'p': 160}), ('self_times([])', {})]))
    results.append(check("Task 2: A percentile from buckets", [('quantile(0.99, [25, 50, 100, 500, 1000], [1178, 1180, 1180, 1180, 1200])', 700.0), ('quantile(0.5, [100, 200], [50, 100])', 100.0), ('quantile(0.75, [100, 200], [50, 100])', 150.0), ('quantile(0.5, [100], [0])', None), ('quantile(0.1, [10, 20], [100, 100])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
