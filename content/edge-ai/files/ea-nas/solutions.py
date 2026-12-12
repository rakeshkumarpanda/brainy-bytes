# 2.2 Neural architecture search: finding fast designs for each device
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


# ================================================================== task 1: MnasNet reward
# Write reward(acc, lat, target, w) returning acc × (lat / target)w, rounded to 4 decimals.
# Why it works: A faster model than the target gets a small bonus.

def reward(acc, lat, target, w):
    return round(acc * (lat / target) ** w, 4)


# ================================================================== task 2: Latency from a lookup table
# Write predict(arch, lut). arch is a list of (depth, width, kernel) per stage. lut maps (width,
# kernel) to the ms of one block. Return the total, depth times block time summed over stages,
# rounded to 2 decimals.
# Why it works: Fast to compute for millions of candidates, but always confirm on the device.

def predict(arch, lut):
    return round(sum(d * lut[(w, k)] for d, w, k in arch), 2)


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: MnasNet reward", [('reward(0.75, 80, 80, -0.07)', 0.75), ('reward(0.78, 160, 80, -0.07)', 0.7431), ('reward(0.7, 40, 80, -0.07)', 0.7348)]))
    results.append(check("Task 2: Latency from a lookup table", [('predict([(1, 16, 3), (1, 24, 3)], {(16, 3): 0.21, (24, 3): 0.30})', 0.51), ('predict([(2, 32, 5), (3, 16, 5)], {(32, 5): 0.7, (16, 5): 0.34})', 2.42), ('predict([], {})', 0)]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
