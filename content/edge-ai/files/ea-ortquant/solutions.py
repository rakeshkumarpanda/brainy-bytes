# 2.1 Quantising with ONNX Runtime: QDQ, 4 bit weights and debugging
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


# ================================================================== task 1: SQNR in decibels
# Write sqnr(x, xq) that returns 10 log10(sum of x squared / sum of (x - xq) squared), rounded to 2
# decimals. If the error is zero return None.
# Why it works: The same number qdq_loss_debug reports per layer.

import math

def sqnr(x, xq):
    s = sum(v * v for v in x)
    n = sum((a - b) ** 2 for a, b in zip(x, xq))
    if n == 0:
        return None
    return round(10 * math.log10(s / n), 2)


# ================================================================== task 2: Size of a 4 bit model
# Write int4_mb(params, block) that returns the size in MB (1e6 bytes), rounded to 1 decimal, when
# every weight takes 4 bits plus a 16 bit scale per block.
# Why it works: Plan memory before you quantise.

def int4_mb(params, block):
    bits = 4 + 16 / block
    return round(params * bits / 8 / 1e6, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: SQNR in decibels", [('sqnr([1.0, 2.0, 3.0], [1.0, 2.0, 3.1])', 31.46), ('sqnr([1.0], [1.0])', None), ('sqnr([3.0, 4.0], [3.0, 3.5])', 20.0)]))
    results.append(check("Task 2: Size of a 4 bit model", [('int4_mb(4096 * 4096, 32)', 9.4), ('int4_mb(1_000_000_000, 128)', 515.6), ('int4_mb(1_000_000, 16)', 0.6)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
