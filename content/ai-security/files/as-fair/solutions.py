# 1.1 Fairness and bias: measuring and reducing unfair outcomes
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


# ================================================================== task 1: Compute an impact ratio
# Write impact_ratio(rates). rates is a dict of group to selection rate. Return the lowest rate
# divided by the highest, rounded to 2 decimals. If the highest rate is 0, return 1.0.
# Why it works: Below 0.8 is a warning sign, not automatic proof of discrimination.

def impact_ratio(rates):
    hi = max(rates.values())
    if hi == 0:
        return 1.0
    return round(min(rates.values()) / hi, 2)


# ================================================================== task 2: True positive rate
# Write tpr(y_true, y_pred). Both are lists of 0 and 1. Return the share of true 1s that were
# predicted 1, rounded to 2 decimals. Return 0.0 if there are no true 1s.
# Why it works: Compute it for each group and compare.

def tpr(y_true, y_pred):
    pos = [p for t, p in zip(y_true, y_pred) if t == 1]
    if not pos:
        return 0.0
    return round(sum(pos) / len(pos), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Compute an impact ratio", [('impact_ratio({"A": 0.3, "B": 0.18})', 0.6), ('impact_ratio({"A": 0.5, "B": 0.5, "C": 0.45})', 0.9), ('impact_ratio({"A": 0, "B": 0})', 1.0)]))
    results.append(check("Task 2: True positive rate", [('tpr([1, 1, 0, 1], [1, 0, 1, 1])', 0.67), ('tpr([0, 0], [1, 1])', 0.0), ('tpr([1, 1], [1, 1])', 1.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
