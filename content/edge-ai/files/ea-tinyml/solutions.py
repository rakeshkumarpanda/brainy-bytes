# 2.1 TinyML: neural networks on microcontrollers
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


# ================================================================== task 1: Peak activation memory
# Write peak(sizes) where sizes are the byte sizes of tensors in order: the input then each layer
# output. Each layer needs its input and output at once. Return the largest sum of two neighbours.
# Why it works: Real planners also handle branches and scratch memory.

def peak(sizes):
    return max(a + b for a, b in zip(sizes, sizes[1:]))


# ================================================================== task 2: Battery days
# Write days(mah, volts, active_mw, sleep_mw, share) returning the battery life in days, rounded to
# 1 decimal, with average power = active × share + sleep × (1 - share).
# Why it works: Real batteries lose some capacity to temperature and age.

def days(mah, volts, active_mw, sleep_mw, share):
    avg = active_mw * share + sleep_mw * (1 - share)
    return round(mah * volts / avg / 24, 1)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Peak activation memory", [('peak([490, 8000, 8000, 64, 12])', 16000), ('peak([100, 50])', 150), ('peak([10, 30, 5])', 40)]))
    results.append(check("Task 2: Battery days", [('days(220, 3.0, 30, 0.01, 0.01)', 88.7), ('days(220, 3.0, 30, 0.01, 1.0)', 0.9), ('days(1000, 3.7, 10, 0, 0.5)', 30.8)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
