# 2.1 Model extraction and theft: protecting the model itself
# Model solutions. Try practice.py first.
# From the Brainy Bytes AI Security and Responsible AI subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported) on made up data.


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


# ================================================================== task 1: Detect boundary crowding
# Write crowding(queries, window). Return the largest number of queries that fit inside any range of
# width window (from a query value q to q + window).
# Why it works: A high count from one account is a warning sign.

def crowding(queries, window):
    qs = sorted(queries)
    best = 0
    for i, q in enumerate(qs):
        best = max(best, sum(1 for r in qs[i:] if r - q <= window))
    return best


# ================================================================== task 2: Check a watermark
# Write matches(keys, answers). keys maps secret inputs to expected answers, answers maps inputs to
# the suspect model’s answers. Return the share of keys whose answer matches, rounded to 2 decimals.
# Missing answers count as no match.
# Why it works: Compare the share with what chance alone would give.

def matches(keys, answers):
    hit = sum(1 for k, v in keys.items() if answers.get(k) == v)
    return round(hit / len(keys), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Detect boundary crowding", [('crowding([1, 2, 3, 50], 2)', 3), ('crowding([10, 40, 70], 5)', 1), ('crowding([], 1)', 0)]))
    results.append(check("Task 2: Check a watermark", [('matches({"a": 1, "b": 2}, {"a": 1, "b": 3})', 0.5), ('matches({"a": 1}, {})', 0.0), ('matches({"a": 1, "b": 2, "c": 3}, {"a": 1, "b": 2, "c": 3})', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
