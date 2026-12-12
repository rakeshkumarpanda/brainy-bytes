# 2.1 LLM quantisation: groups, GPTQ, AWQ and GGUF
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


# ================================================================== task 1: Bits per weight with group scales
# Write bpw(bits, scale_bits, group) returning bits + scale_bits / group, rounded to 3 decimals.
# Why it works: Q4_0 and Q8_0 in llama.cpp are exactly 4.5 and 8.5 bpw.

def bpw(bits, scale_bits, group):
    return round(bits + scale_bits / group, 3)


# ================================================================== task 2: Model file size
# Write file_gb(params, bpw) returning the size in GB (109 bytes) rounded to 2 decimals, and
# tok_s(gbs, size_gb) returning the most tokens per second, bandwidth divided by size, rounded to 1
# decimal.
# Why it works: Real speeds are lower, but this upper bound is a good first guess.

def file_gb(params, bpw):
    return round(params * bpw / 8 / 1e9, 2)

def tok_s(gbs, size_gb):
    return round(gbs / size_gb, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Bits per weight with group scales", [('bpw(4, 16, 32)', 4.5), ('bpw(4, 16, 128)', 4.125), ('bpw(8, 16, 32)', 8.5)]))
    results.append(check("Task 2: Model file size", [('file_gb(8.03e9, 4.89)', 4.91), ('file_gb(1.24e9, 8.5)', 1.32), ('tok_s(100, 4.91)', 20.4), ('tok_s(60, 0.75)', 80.0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
