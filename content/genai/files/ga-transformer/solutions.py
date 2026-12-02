# 2.1 The transformer inside an LLM: attention, blocks and the KV cache
# Model solutions. Try practice.py first.
# From the Brainy Bytes Generative AI and LLM Engineering subject. Run it with: python3 <this file>
# It runs offline with plain Python (and NumPy where imported). No API key is needed.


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


# ================================================================== task 1: Softmax for one causal row
# Write causal_row(scores, i). scores is a list of n numbers for row i. Positions after i are
# masked. Return a list of n weights rounded to 3 decimals: softmax over positions 0 to i, and 0.0
# for later positions.
# Why it works: This is exactly one row of the attention table in the animation.

import math

def causal_row(scores, i):
    allowed = scores[:i + 1]
    m = max(allowed)
    e = [math.exp(s - m) for s in allowed]
    total = sum(e)
    return [round(v / total, 3) for v in e] + [0.0] * (len(scores) - i - 1)


# ================================================================== task 2: KV cache calculator
# Write kv_gb(layers, d, tokens, bytes_per) that returns the KV cache size in gigabytes (1e9 bytes)
# rounded to 2 decimals, using 2 × layers × d × tokens × bytes_per.
# Why it works: Serving engineers use this to decide how many users fit on one GPU.

def kv_gb(layers, d, tokens, bytes_per):
    return round(2 * layers * d * tokens * bytes_per / 1e9, 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Softmax for one causal row", [('causal_row([1, 1, 5], 1)', [0.5, 0.5, 0.0]), ('causal_row([0, 0, 0], 0)', [1.0, 0.0, 0.0]), ('causal_row([2, 0], 1)', [0.881, 0.119])]))
    results.append(check("Task 2: KV cache calculator", [('kv_gb(32, 4096, 8000, 2)', 4.19), ('kv_gb(1, 1000, 1000, 1)', 0.0), ('kv_gb(80, 8192, 1000, 2)', 2.62)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
