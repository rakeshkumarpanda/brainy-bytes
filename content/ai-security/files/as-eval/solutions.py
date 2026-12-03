# 1.2 Evaluating AI systems: test sets, metrics and confidence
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


# ================================================================== task 1: Confidence interval
# Write ci95(passed, n). Return a tuple (low, high) for p ± 1.96 × √(p(1 − p)/n), clipped to 0 and
# 1, each rounded to 3 decimals.
# Why it works: At 100 percent the simple formula gives zero width. Real reports use better
# intervals for such cases.

import math

def ci95(passed, n):
    p = passed / n
    h = 1.96 * math.sqrt(p * (1 - p) / n)
    return (round(max(0.0, p - h), 3), round(min(1.0, p + h), 3))


# ================================================================== task 2: Release gate
# Write gate(metrics, rules). rules maps a metric to (op, limit) with op ">=" or "<=". Return the
# sorted list of metrics that fail their rule. A metric missing from metrics fails.
# Why it works: Run it in CI before every release.

def gate(metrics, rules):
    bad = []
    for m, (op, lim) in rules.items():
        v = metrics.get(m)
        if v is None or (op == ">=" and v < lim) or (op == "<=" and v > lim):
            bad.append(m)
    return sorted(bad)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Confidence interval", [('ci95(45, 50)', (0.817, 0.983)), ('ci95(50, 50)', (1.0, 1.0)), ('ci95(450, 500)', (0.874, 0.926))]))
    results.append(check("Task 2: Release gate", [('gate({"acc": 0.91, "harm": 0.01}, {"acc": (">=", 0.9), "harm": ("<=", 0.005)})', ['harm']), ('gate({}, {"acc": (">=", 0.9)})', ['acc']), ('gate({"a": 1}, {})', [])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
