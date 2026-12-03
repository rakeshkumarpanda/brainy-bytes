# 1.1 Evaluating LLM applications
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Pass rate
# Write passrate(scores, bar) that returns the percent of scores at or above bar, rounded to 1
# decimal. Return 0.0 for an empty list.
# Why it works: Track this number for every version you test.

def passrate(scores, bar):
    if not scores:
        return 0.0
    return round(sum(s >= bar for s in scores) / len(scores) * 100, 1)


# ================================================================== task 2: Find regressions
# Write regressions(old, new, bar). old and new map case names to scores. Return the sorted case
# names that passed in old (score at least bar) and fail in new.
# Why it works: These are the cases to read first in any comparison.

def regressions(old, new, bar):
    return sorted(k for k in old if old[k] >= bar and new[k] < bar)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Pass rate", [('passrate([9, 8, 6, 7, 4, 5, 3, 8], 7)', 50.0), ('passrate([], 7)', 0.0), ('passrate([7, 7, 7], 7)', 100.0)]))
    results.append(check("Task 2: Find regressions", [('regressions({"a": 9, "b": 8, "c": 3}, {"a": 6, "b": 8, "c": 9}, 7)', ['a']), ('regressions({"x": 7}, {"x": 7}, 7)', []), ('regressions({"q": 8, "p": 9}, {"q": 2, "p": 1}, 7)', ['p', 'q'])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
