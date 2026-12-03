# 1.2 Explainability: showing why a model decided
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


# ================================================================== task 1: Linear SHAP values
# Write pushes(weights, x, mean). All three are lists of the same length. Return a list of weight
# times (value minus mean) for each feature, each rounded to 2 decimals.
# Why it works: Add the average prediction and the pushes to get the final score.

def pushes(weights, x, mean):
    return [round(float(w * (v - m)), 2) for w, v, m in zip(weights, x, mean)]


# ================================================================== task 2: Debt counterfactual
# Write debt_cut(score, per_unit, line). Each unit of debt removed adds per_unit to the score.
# Return how many units must be removed to reach line, rounded to 1 decimal, or 0 if the score
# already reaches it.
# Why it works: Only suggest changes a person can really make.

def debt_cut(score, per_unit, line):
    if score >= line:
        return 0
    return round((line - score) / per_unit, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Linear SHAP values", [('pushes([0.5, -0.6], [45, 50], [50, 30])', [-2.5, -12.0]), ('pushes([1], [3], [3])', [0.0]), ('pushes([2, 1], [1, 4], [0, 0])', [2.0, 4.0])]))
    results.append(check("Task 2: Debt counterfactual", [('debt_cut(32.5, 0.6, 50)', 29.2), ('debt_cut(60, 0.6, 50)', 0), ('debt_cut(40, 2, 50)', 5.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
