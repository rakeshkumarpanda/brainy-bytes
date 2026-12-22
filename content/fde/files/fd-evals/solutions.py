# 3.10 Evals as acceptance tests
# Model solutions. Try practice.py first.
# From the Brainy Bytes Forward Deployed Engineer subject. Run it with: python3 <this file>
# It runs offline with plain Python on made up data. Models and customer systems are small stand ins.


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


# ================================================================== task 1: Which metrics miss the signed thresholds
# Write misses(results, thresholds). Both are dicts from metric name to a number. Return a sorted
# list of the metric names in thresholds whose result is below the threshold. A metric missing from
# results counts as 0.
# Why it works: A missing metric must fail the gate. A suite that silently skips a metric is worse
# than no suite.

def misses(results, thresholds):
    return sorted(m for m, floor in thresholds.items() if results.get(m, 0) < floor)


# ================================================================== task 2: Cohen’s kappa
# Write kappa(a, b). a and b are lists of labels of the same length from two raters. po is the share
# of positions where they agree. pe is the sum over every label used by either rater of (share of a
# with that label) times (share of b with that label). Return (po − pe) / (1 − pe) rounded to 2
# decimals. If pe is 1, return 1.0.
# Why it works: Kappa tells you whether the answer key is trustworthy before you measure anything
# against it.

def kappa(a, b):
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in set(a) | set(b))
    if pe == 1:
        return 1.0
    return round((po - pe) / (1 - pe), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Which metrics miss the signed thresholds", [('misses({"task": 0.9, "grounded": 0.94}, {"task": 0.85, "grounded": 0.95})', ['grounded']), ('misses({"task": 0.9}, {"task": 0.85, "redflag": 1.0})', ['redflag']), ('misses({"a": 1.0, "b": 1.0}, {"b": 0.5, "a": 0.5})', []), ('misses({}, {"z": 0.1, "y": 0.2})', ['y', 'z'])]))
    results.append(check("Task 2: Cohen’s kappa", [('kappa(["P", "F"], ["P", "F"])', 1.0), ('kappa(["P", "P", "F", "F"], ["P", "F", "P", "F"])', 0.0), ('kappa(list("PPFPPFPPFPPP"), list("PFFPPFPPPPPF"))', 0.4), ('kappa(["P", "P"], ["P", "P"])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
