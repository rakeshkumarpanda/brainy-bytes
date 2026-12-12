# 1.3 Quantisation aware training: teaching a model to live with fewer bits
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


# ================================================================== task 1: Fake quantisation
# Write fq(x, s, bits) returning s × clamp(round(x / s), -qmax, qmax) with qmax = 2bits - 1 - 1,
# rounded to 4 decimals.
# Why it works: In QAT this runs in the forward pass for every weight.

def fq(x, s, bits):
    qmax = 2 ** (bits - 1) - 1
    q = max(-qmax, min(qmax, round(x / s)))
    return round(q * s, 4)


# ================================================================== task 2: Straight through gradient
# Write ste_grad(xs, s, bits, upstream). For each x in the list xs, return upstream if -qmax ≤ x / s
# ≤ qmax, else 0, as a list.
# Why it works: Blocking outside the range stops weights drifting further past the grid.

def ste_grad(xs, s, bits, upstream):
    qmax = 2 ** (bits - 1) - 1
    return [upstream if -qmax <= x / s <= qmax else 0 for x in xs]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Fake quantisation", [('fq(0.27, 0.1, 4)', 0.3), ('fq(1.5, 0.1, 4)', 0.7), ('fq(-0.04, 0.1, 8)', 0.0), ('fq(-2.0, 0.5, 2)', -0.5)]))
    results.append(check("Task 2: Straight through gradient", [('ste_grad([0.1, 0.9, -0.2], 0.1, 4, 1.0)', [1.0, 0, 1.0]), ('ste_grad([0.7, -0.7], 0.1, 4, 2.0)', [2.0, 2.0])]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
