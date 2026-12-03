# 1.1 Adversarial examples and robustness: measuring and hardening models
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


# ================================================================== task 1: Margin of a linear model
# Write margin(w, b, x) for lists w and x. Return |w · x + b| divided by the length of w, rounded to
# 3 decimals.
# Why it works: Margins tell you which predictions are fragile.

import math

def margin(w, b, x):
    score = sum(a * c for a, c in zip(w, x)) + b
    return round(abs(score) / math.sqrt(sum(a * a for a in w)), 3)


# ================================================================== task 2: Robust accuracy for a linear model
# Write robust_acc(w, b, X, y, eps). A point counts as robust if its prediction (1 when w · x + b is
# above 0, else 0) equals its label y and its margin is greater than eps. Return the share of robust
# points rounded to 3 decimals.
# Why it works: For linear models this is exact. For deep models, tools estimate it.

import math

def robust_acc(w, b, X, y, eps):
    n = math.sqrt(sum(a * a for a in w))
    good = 0
    for x, t in zip(X, y):
        s = sum(a * c for a, c in zip(w, x)) + b
        if int(s > 0) == t and abs(s) / n > eps:
            good += 1
    return round(good / len(X), 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Margin of a linear model", [('margin([3, 4], -2, [1, 1])', 1.0), ('margin([1, 0], 0, [2, 5])', 2.0), ('margin([2, -1], -1, [0.9, 0.7])', 0.045)]))
    results.append(check("Task 2: Robust accuracy for a linear model", [('robust_acc([1, 0], 0, [[2, 0], [0.5, 0], [-1, 0]], [1, 1, 0], 0.6)', 0.667), ('robust_acc([1, 0], 0, [[2, 0]], [0], 0.1)', 0.0), ('robust_acc([0, 2], 0, [[0, 3]], [1], 1)', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
