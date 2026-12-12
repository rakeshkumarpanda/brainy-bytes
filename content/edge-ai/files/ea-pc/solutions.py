# 3.1 AI PCs: NPUs, Windows ML and Apple silicon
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


# ================================================================== task 1: Time from TOPS
# Write ms(gops, tops, use): time in milliseconds for gops billion operations at tops trillion per
# second, reaching a share use of the peak. Round to 3 decimals.
# Why it works: A first estimate before you measure.

def ms(gops, tops, use):
    return round(gops * 1e9 / (tops * 1e12 * use) * 1000, 3)


# ================================================================== task 2: Least energy
# Write best(units) where units is a list of [name, ms, watts]. Return the name with the lowest
# energy per run (ms × watts).
# Why it works: The fastest unit is not always the most efficient.

def best(units):
    return min(units, key=lambda u: u[1] * u[2])[0]


if __name__ == "__main__":
    results = []
    results.append(check("Task 1: Time from TOPS", [('ms(8, 45, 0.25)', 0.711), ('ms(8, 2, 0.5)', 8.0), ('ms(1, 1, 1)', 1.0)]))
    results.append(check("Task 2: Least energy", [('best([["CPU", 8.0, 15], ["GPU", 1.3, 25], ["NPU", 0.7, 4]])', 'NPU'), ('best([["A", 10, 1], ["B", 1, 20]])', 'A')]))
    if all(results):
        print("Every task passes. Well done!")
    else:
        print("Some tests fail. Read the FAIL lines, fix the code and run the file again.")
