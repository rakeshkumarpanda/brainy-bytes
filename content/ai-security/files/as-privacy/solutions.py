# 1.3 Privacy attacks and differential privacy: models that forget the details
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


# ================================================================== task 1: Audit advantage
# Write advantage(members, others, t). A loss below t is guessed as a member. Return TPR minus FPR
# rounded to 2 decimals.
# Why it works: Report this number for every model trained on personal data.

def advantage(members, others, t):
    tpr = sum(l < t for l in members) / len(members)
    fpr = sum(l < t for l in others) / len(others)
    return round(tpr - fpr, 2)


# ================================================================== task 2: Clip gradients
# Write clip(grads, C). grads is a list of gradient lists. Scale each one so its length is at most C
# (leave shorter ones unchanged). Round every number to 3 decimals.
# Why it works: Clipping is the half of DP-SGD that bounds each person’s influence.

import math

def clip(grads, C):
    out = []
    for g in grads:
        n = math.sqrt(sum(v * v for v in g))
        s = min(1, C / n) if n > 0 else 1
        out.append([round(v * s, 3) for v in g])
    return out


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Audit advantage", [('advantage([0.1, 0.2], [0.5, 0.05], 0.3)', 0.5), ('advantage([0.5], [0.5], 0.3)', 0.0), ('advantage([0.01, 0.02], [0.9, 0.8], 0.1)', 1.0)]))
    results.append(check("Task 2: Clip gradients", [('clip([[3, 4]], 1)', [[0.6, 0.8]]), ('clip([[0.3, 0.4], [6, 8]], 1)', [[0.3, 0.4], [0.6, 0.8]]), ('clip([[0, 0]], 1)', [[0, 0]])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
