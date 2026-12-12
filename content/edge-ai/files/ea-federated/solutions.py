# 1.2 Federated learning: training across devices without collecting data
# Model solutions. Try practice.py first.
# From the Brainy Bytes Edge AI and Small Models subject. Run it with: python3 <this file>
# It runs offline with Python and NumPy (some files also need onnx, onnxruntime or torch, as their imports show).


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


# ================================================================== task 1: Weighted average of client weights
# Write fedavg(updates) where updates is a list of [weights list, n]. Return the weighted average
# weights, each rounded to 3 decimals.
# Why it works: This is the server side of FedAvg.

def fedavg(updates):
    total = sum(n for _, n in updates)
    dim = len(updates[0][0])
    return [round(sum(w[i] * n for w, n in updates) / total, 3) for i in range(dim)]


# ================================================================== task 2: Clip an update
# Write clip(u, c) that scales the list u so its length (square root of the sum of squares) is at
# most c. Return the numbers rounded to 3 decimals.
# Why it works: Clipping limits what any one device can do to the model.

import math

def clip(u, c):
    n = math.sqrt(sum(x * x for x in u))
    s = min(1.0, c / n) if n > 0 else 1.0
    return [round(x * s, 3) for x in u]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Weighted average of client weights", [('fedavg([[[2.0, 0.0], 100], [[1.0, 4.0], 300]])', [1.25, 3.0]), ('fedavg([[[5.0], 1]])', [5.0])]))
    results.append(check("Task 2: Clip an update", [('clip([3.0, 4.0], 2.0)', [1.2, 1.6]), ('clip([0.3, 0.4], 2.0)', [0.3, 0.4]), ('clip([0.0, 0.0], 1.0)', [0.0, 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
