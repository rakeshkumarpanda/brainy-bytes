# 2.1 Latency, memory and energy budgets: will it fit?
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


# ================================================================== task 1: Weight memory in MB
# Write weight_mb(params, bits) that returns the weight memory in megabytes (1 MB = 106 bytes),
# rounded to 1 decimal.
# Why it works: This one line is the first check for any edge model.

def weight_mb(params, bits):
    return round(params * bits / 8 / 1e6, 1)


# ================================================================== task 2: KV cache size
# Write kv_mb(layers, kv_heads, head_dim, tokens, nbytes) that returns the KV cache size in MB (106
# bytes), rounded to 1 decimal. Remember one key and one value per token per layer.
# Why it works: Long contexts on phones are limited by this number as much as by the weights.

def kv_mb(layers, kv_heads, head_dim, tokens, nbytes):
    return round(2 * layers * kv_heads * head_dim * tokens * nbytes / 1e6, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Weight memory in MB", [('weight_mb(1.24e9, 4)', 620.0), ('weight_mb(3.5e6, 32)', 14.0), ('weight_mb(110e6, 8)', 110.0)]))
    results.append(check("Task 2: KV cache size", [('kv_mb(16, 8, 64, 1024, 2)', 33.6), ('kv_mb(16, 8, 64, 8192, 1)', 134.2), ('kv_mb(32, 8, 128, 4096, 2)', 536.9)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
