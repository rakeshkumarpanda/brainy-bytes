# 1.2 Running language models locally: memory, speed and engines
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


# ================================================================== task 1: KV cache size
# Write kv_gb(layers, kv_heads, head_dim, tokens, bytes_per) returning the KV cache in GB (1e9
# bytes), rounded to 2 decimals. Remember the factor 2 for keys and values.
# Why it works: Quantising the KV cache to 8 bits halves it.

def kv_gb(layers, kv_heads, head_dim, tokens, bytes_per):
    return round(2 * layers * kv_heads * head_dim * tokens * bytes_per / 1e9, 2)


# ================================================================== task 2: The decode limit
# Write max_tps(params_b, bpw, bandwidth_gbs): weights in GB are params_b × bpw / 8. Return
# bandwidth divided by that, rounded to 1 decimal.
# Why it works: Real speeds come out lower, but this sets the ceiling.

def max_tps(params_b, bpw, bandwidth_gbs):
    return round(bandwidth_gbs / (params_b * bpw / 8), 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: KV cache size", [('kv_gb(32, 8, 128, 4096, 2)', 0.54), ('kv_gb(32, 8, 128, 32768, 2)', 4.29), ('kv_gb(26, 4, 256, 8192, 2)', 0.87)]))
    results.append(check("Task 2: The decode limit", [('max_tps(8.03, 4.89, 120)', 24.4), ('max_tps(2, 4, 60)', 60.0), ('max_tps(8, 16, 400)', 25.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
