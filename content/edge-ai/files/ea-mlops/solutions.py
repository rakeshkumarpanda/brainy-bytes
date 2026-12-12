# 2.1 Edge MLOps: shipping and watching models on device fleets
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


# ================================================================== task 1: Population stability index
# Write psi(e, a) for two lists of shares that each sum to 1 and have no zeros. Return the sum of
# (a_i - e_i) × ln(a_i / e_i), rounded to 3 decimals.
# Why it works: Real systems add a tiny number to empty bins to avoid division by zero.

import math

def psi(e, a):
    return round(sum((y - x) * math.log(y / x) for x, y in zip(e, a)), 3)


# ================================================================== task 2: A rollout gate
# Write gate(base_crash, base_ms, crash, ms) returning "continue" if crash is at most 1.5 ×
# base_crash and ms at most 1.1 × base_ms, else "halt".
# Why it works: Write gates down before the rollout.

def gate(base_crash, base_ms, crash, ms):
    return "continue" if crash <= base_crash * 1.5 and ms <= base_ms * 1.1 else "halt"


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Population stability index", [('psi([0.5, 0.5], [0.5, 0.5])', 0.0), ('psi([0.1, 0.9], [0.2, 0.8])', 0.081), ('psi([0.25, 0.25, 0.5], [0.5, 0.25, 0.25])', 0.347)]))
    results.append(check("Task 2: A rollout gate", [('gate(0.002, 18.0, 0.0025, 18.9)', 'continue'), ('gate(0.002, 18.0, 0.009, 19.2)', 'halt'), ('gate(0.002, 18.0, 0.002, 20.0)', 'halt')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
