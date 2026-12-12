# 1.2 Post training quantisation: calibration, per channel scales and debugging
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


# ================================================================== task 1: A percentile range
# Write pct_max(values, keep) that sorts the values and returns the value at index int(keep × (n -
# 1)), where keep is a share such as 0.99. This is a simple percentile.
# Why it works: Real tools interpolate between values, but the idea is the same.

def pct_max(values, keep):
    v = sorted(values)
    return v[int(keep * (len(v) - 1))]


# ================================================================== task 2: Fold batch norm
# Write fold(w, b, gamma, beta, mean, var, eps) for a list of weights w of one channel. Return
# [folded weights, folded bias], each number rounded to 4 decimals, with k = gamma / sqrt(var +
# eps), w′ = w k, b′ = (b - mean) k + beta.
# Why it works: Exporters and converters do this for every Conv plus BatchNorm pair.

import math

def fold(w, b, gamma, beta, mean, var, eps):
    k = gamma / math.sqrt(var + eps)
    return [[round(x * k, 4) for x in w], round((b - mean) * k + beta, 4)]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: A percentile range", [('pct_max([1, 2, 3, 4, 100], 0.75)', 4), ('pct_max(list(range(101)), 0.99)', 99), ('pct_max([5], 0.5)', 5)]))
    results.append(check("Task 2: Fold batch norm", [('fold([0.8, -0.3], 0.1, 1.5, 0.2, 0.4, 0.09, 0)', [[4.0, -1.5], -1.3]), ('fold([1.0], 0.0, 1.0, 0.0, 0.0, 1.0, 0)', [[1.0], 0.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
