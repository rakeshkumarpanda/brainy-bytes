# 2.1 Serving LLMs at scale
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


# ================================================================== task 1: KV cache size
# Write kvbytes(layers, kv_heads, head_dim, bytes_per, tokens) that returns 2 × layers × kv_heads ×
# head_dim × bytes_per × tokens.
# Why it works: With grouped query attention, kv_heads is smaller than the number of query heads,
# which shrinks the cache.

def kvbytes(layers, kv_heads, head_dim, bytes_per, tokens):
    return 2 * layers * kv_heads * head_dim * bytes_per * tokens


# ================================================================== task 2: Cost per million tokens
# Write permillion(dollars_per_hour, tokens_per_second) that returns the dollars per million tokens,
# rounded to 3 decimals. Return None if tokens_per_second is 0.
# Why it works: Throughput depends on batch size, so measure it under realistic load.

def permillion(dollars_per_hour, tokens_per_second):
    if tokens_per_second == 0:
        return None
    return round(dollars_per_hour / (tokens_per_second * 3600) * 1_000_000, 3)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: KV cache size", [('kvbytes(32, 8, 128, 2, 1)', 131072), ('kvbytes(32, 8, 128, 2, 8192)', 1073741824), ('kvbytes(80, 8, 128, 1, 1000)', 163840000)]))
    results.append(check("Task 2: Cost per million tokens", [('permillion(2.0, 1500)', 0.37), ('permillion(2.0, 60)', 9.259), ('permillion(2.0, 0)', None)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
